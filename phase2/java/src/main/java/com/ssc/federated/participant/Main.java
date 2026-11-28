package com.ssc.federated.participant;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.Arrays;

/**
 * Participant C (Java) of the federated learning framework.
 *
 * <pre>
 *   java -jar target/participant-c.jar                                  (interactive setup)
 *   java -jar target/participant-c.jar --name "Participant C" --data 28,30,32
 *   java -jar target/participant-c.jar --help
 * </pre>
 */
public final class Main {

    private Main() { }

    public static void main(String[] args) {
        System.exit(run(args));
    }

    static int run(String[] args) {
        if (Arrays.asList(args).contains("-h") || Arrays.asList(args).contains("--help")) {
            System.out.println(Config.USAGE);
            return 0;
        }
        Path baseDir = Path.of("").toAbsolutePath();

        Config config;
        try {
            if (args.length == 0 && System.console() != null) {
                BufferedReader in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
                config = new Interview(question -> readLine(in, question), System.out::println, baseDir).run();
                if (config == null) {
                    System.out.println("Not registered. Bye!");
                    return 0;
                }
            } else {
                config = Config.fromArgs(args, baseDir);
            }
        } catch (ConfigException e) {
            System.err.println("Error: " + e.getMessage());
            System.err.println();
            System.err.println(Config.USAGE);
            return 2;
        }

        Log log = new Log(config.name());
        Participant participant = new Participant(config, log);

        // Ctrl+C -> shut the service down cleanly before the program ends
        Thread shutdownHook = new Thread(() -> {
            log.info("Ctrl+C received - shutting down");
            participant.stop();
        });
        Runtime.getRuntime().addShutdownHook(shutdownHook);

        try {
            log.info("starting with " + config.data().size() + " samples, sending logs to "
                    + (config.logServer().isEmpty() ? "nowhere (logging off)" : config.logServer()));
            participant.run();
            return 0;
        } catch (ConfigException e) {
            log.error(e.getMessage());
            return 1;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return 1;
        } finally {
            try {
                Runtime.getRuntime().removeShutdownHook(shutdownHook);
            } catch (IllegalStateException ignored) {
                // already shutting down because of Ctrl+C
            }
        }
    }

    private static String readLine(BufferedReader in, String question) {
        System.out.print(question);
        System.out.flush();
        try {
            return in.readLine();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
