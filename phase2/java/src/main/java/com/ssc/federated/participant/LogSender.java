package com.ssc.federated.participant;

import com.ssc.federated.LogAck;
import com.ssc.federated.LogEntry;
import com.ssc.federated.LogEvent;
import com.ssc.federated.LogServiceGrpc;
import io.grpc.Context;
import io.grpc.Grpc;
import io.grpc.InsecureChannelCredentials;
import io.grpc.ManagedChannel;
import io.grpc.Status;
import io.grpc.stub.StreamObserver;

import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.Consumer;

/**
 * Client of the Log Service. Logs are sent asynchronously: a slow or stopped log server
 * never blocks or breaks training - the participant just warns once.
 */
public class LogSender implements AutoCloseable {

    private static final long SEND_TIMEOUT_MS = 2_000;

    private final String address;
    private final String source;
    private final Log log;
    private final ManagedChannel channel;
    private final LogServiceGrpc.LogServiceStub stub;
    private final AtomicBoolean reachable = new AtomicBoolean(true);

    public LogSender(String address, String source, Log log) {
        this.address = address;
        this.source = source;
        this.log = log;
        this.channel = Grpc.newChannelBuilder(address, InsecureChannelCredentials.create()).build();
        this.stub = LogServiceGrpc.newStub(channel);
    }

    /** Sends one log entry in the background; `fill` sets the event-specific fields. Never throws. */
    public void send(LogEvent event, Consumer<LogEntry.Builder> fill) {
        LogEntry.Builder entry = LogEntry.newBuilder()
                .setSource(source)
                .setLanguage("Java")
                .setEvent(event)
                .setTimestampMs(System.currentTimeMillis());
        fill.accept(entry);

        // Context.ROOT: the log call must not belong to the coordinator's SendTrainingTask call,
        // otherwise gRPC cancels it as soon as we answer the coordinator.
        Context.ROOT.run(() -> sendNow(entry.build()));
    }

    private void sendNow(LogEntry entry) {
        stub.withDeadlineAfter(SEND_TIMEOUT_MS, TimeUnit.MILLISECONDS).sendLog(entry, new StreamObserver<>() {
            @Override public void onNext(LogAck ack) { }

            @Override public void onError(Throwable error) {
                if (reachable.getAndSet(false)) {     // warn once, not for every log line
                    log.warn("log server at " + address + " not reachable (" + Status.fromThrowable(error)
                            + ") - training continues without logs");
                }
            }

            @Override public void onCompleted() {
                if (!reachable.getAndSet(true)) {
                    log.warn("log server at " + address + " reachable again");
                }
            }
        });
    }

    /** Lets the logs that are still being sent finish, then closes the connection. */
    @Override
    public void close() {
        channel.shutdown();
        try {
            if (!channel.awaitTermination(SEND_TIMEOUT_MS + 500, TimeUnit.MILLISECONDS)) channel.shutdownNow();
        } catch (InterruptedException e) {
            channel.shutdownNow();
            Thread.currentThread().interrupt();
        }
    }
}
