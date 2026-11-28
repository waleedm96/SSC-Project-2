package com.ssc.federated.participant;

import com.ssc.federated.CoordinatorServiceGrpc;
import com.ssc.federated.LogEvent;
import com.ssc.federated.RegisterParticipantRequest;
import io.grpc.Grpc;
import io.grpc.InsecureChannelCredentials;
import io.grpc.ManagedChannel;
import io.grpc.Server;
import io.grpc.Status;
import io.grpc.StatusRuntimeException;
import io.grpc.netty.shaded.io.grpc.netty.NettyServerBuilder;

import java.io.IOException;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * The participant (push model):
 *   1. start its own gRPC server (ParticipantService) on host:port
 *   2. register that address with the coordinator (retry with backoff while it is down)
 *   3. wait - the coordinator calls SendTrainingTask for every round
 */
public class Participant {

    private static final long RPC_TIMEOUT_MS = 5_000;

    private final String name;
    private final String coordinatorAddress;
    private final String host;
    private final int port;
    private final Log log;
    private final long firstRetryDelayMs;
    private final long maxRetryDelayMs;
    private final TrainingService service;
    private final LogSender logSender;            // may be null (logging off)
    private final CountDownLatch stopped = new CountDownLatch(1);

    private volatile Server server;
    private volatile String address;
    private volatile boolean registered;

    public Participant(String name, LocalTrainer trainer, String coordinatorAddress, String host, int port,
                       Log log, long firstRetryDelayMs, long maxRetryDelayMs, LogSender logSender) {
        this.name = name;
        this.coordinatorAddress = coordinatorAddress;
        this.host = host;
        this.port = port;
        this.log = log;
        this.firstRetryDelayMs = firstRetryDelayMs;
        this.maxRetryDelayMs = maxRetryDelayMs;
        this.logSender = logSender;
        this.service = new TrainingService(trainer, log, logSender);
    }

    /** Without logging to the log server. */
    public Participant(String name, LocalTrainer trainer, String coordinatorAddress,
                       String host, int port, Log log, long firstRetryDelayMs, long maxRetryDelayMs) {
        this(name, trainer, coordinatorAddress, host, port, log, firstRetryDelayMs, maxRetryDelayMs, null);
    }

    public Participant(Config config, Log log) {
        this(config.name(), new LocalTrainer(config.data()), config.coordinator(), config.host(), config.port(),
                log, 1_000, 10_000,
                config.logServer().isEmpty() ? null : new LogSender(config.logServer(), config.name(), log));
    }

    public String address() { return address; }
    public boolean isRegistered() { return registered; }
    public int roundsTrained() { return service.roundsTrained(); }

    static boolean isLocal(String host) {
        return host.equals("127.0.0.1") || host.equals("localhost");
    }

    /** The IP address this computer uses to reach targetHost (127.0.0.1 if it is this computer). */
    static String ownIpTowards(String targetHost) {
        if (isLocal(targetHost)) return "127.0.0.1";
        try (DatagramSocket probe = new DatagramSocket()) {
            probe.connect(InetAddress.getByName(targetHost), 9);   // no packet is sent; it only picks the network card
            String ip = probe.getLocalAddress().getHostAddress();
            return ip.equals("0.0.0.0") ? "127.0.0.1" : ip;
        } catch (IOException e) {
            return "127.0.0.1";
        }
    }

    /** Starts the ParticipantService. Port 0 means: let the system pick a free port. */
    public String startServer() throws ConfigException {
        // the address we tell the coordinator, so it can call us back with training tasks
        String coordinatorHost = coordinatorAddress.substring(0, coordinatorAddress.lastIndexOf(':'));
        String advertised = host.equals("auto") ? ownIpTowards(coordinatorHost) : host;
        String bindHost = isLocal(advertised) ? "127.0.0.1" : "0.0.0.0";   // 0.0.0.0 = reachable from other computers
        try {
            server = NettyServerBuilder.forAddress(new InetSocketAddress(bindHost, port))
                    .addService(service)
                    .build()
                    .start();
        } catch (IOException e) {
            throw new ConfigException("Cannot listen on " + bindHost + ":" + port + " (" + e.getMessage() + ")");
        }
        address = advertised + ":" + server.getPort();
        service.setAddress(address);
        log.info("ParticipantService listening on " + address);
        return address;
    }

    /**
     * Registers with the coordinator, retrying with exponential backoff while it is not reachable.
     * Returns true once registered, false if stop() was called first.
     */
    public boolean register() throws ConfigException {
        long delay = firstRetryDelayMs;
        ManagedChannel channel = Grpc.newChannelBuilder(coordinatorAddress, InsecureChannelCredentials.create()).build();
        try {
            while (stopped.getCount() > 0) {
                try {
                    CoordinatorServiceGrpc.newBlockingStub(channel)
                            .withDeadlineAfter(RPC_TIMEOUT_MS, TimeUnit.MILLISECONDS)
                            .registerParticipant(RegisterParticipantRequest.newBuilder()
                                    .setParticipantIpAddr(address)
                                    .setName(name)
                                    .build());
                    registered = true;
                    log.info("registered with the coordinator at " + coordinatorAddress
                            + " - waiting for training tasks");
                    if (logSender != null) {
                        logSender.send(LogEvent.PARTICIPANT_REGISTERED, entry -> entry.setSourceAddress(address));
                    }
                    return true;
                } catch (StatusRuntimeException e) {
                    Status.Code code = e.getStatus().getCode();
                    if (code != Status.Code.UNAVAILABLE && code != Status.Code.DEADLINE_EXCEEDED) {
                        throw new ConfigException("Coordinator refused the registration: "
                                + e.getStatus().getDescription());
                    }
                    log.warn("coordinator at " + coordinatorAddress + " not reachable - retrying in "
                            + delay + " ms");
                    if (stopped.await(delay, TimeUnit.MILLISECONDS)) break;   // stop() was called
                    delay = Math.min(delay * 2, maxRetryDelayMs);
                }
            }
            return false;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return false;
        } finally {
            channel.shutdownNow();
        }
    }

    /** Starts the service, registers, then serves training tasks until stop() is called. */
    public void run() throws ConfigException, InterruptedException {
        startServer();
        try {
            if (register()) stopped.await();
        } finally {
            stop();
        }
    }

    /** Stops registering and shuts the service down (safe to call more than once). */
    public synchronized void stop() {
        if (server != null) {
            server.shutdown();
            try {
                if (!server.awaitTermination(2, TimeUnit.SECONDS)) server.shutdownNow();
            } catch (InterruptedException e) {
                server.shutdownNow();
                Thread.currentThread().interrupt();
            }
            server = null;
            log.info("stopped after " + roundsTrained() + " round(s)");
            if (logSender != null) logSender.close();     // sends the last logs first
        }
        stopped.countDown();
    }
}
