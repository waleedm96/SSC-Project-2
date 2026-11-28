package com.ssc.federated.participant;

import java.nio.file.Path;
import java.util.List;
import java.util.Locale;
import java.util.function.Consumer;
import java.util.stream.Collectors;

/** Interactive setup: asks for the name, local data and coordinator address (like participants A and B). */
public class Interview {

    /** Asks one question and returns the answer (null when the input has ended). */
    public interface Asker {
        String ask(String question);
    }

    private interface Check<T> {
        T apply(String answer) throws ConfigException;
    }

    private final Asker asker;
    private final Consumer<String> out;
    private final Path baseDir;

    public Interview(Asker asker, Consumer<String> out, Path baseDir) {
        this.asker = asker;
        this.out = out;
        this.baseDir = baseDir;
    }

    /** Runs the setup. Returns the config, or null if the user cancelled. */
    public Config run() {
        out.accept("");
        out.accept("===== Federated Learning - Participant setup (Java) =====");
        out.accept("Your data stays on this machine. Only the training result is sent to the coordinator.");
        out.accept("Press Enter to accept the value in [brackets].");
        out.accept("");

        String name = askUntilValid("Participant name [" + Config.DEFAULT_NAME + "]: ",
                answer -> answer.isEmpty() ? Config.DEFAULT_NAME : answer);
        if (name == null) return null;

        List<Double> data = askUntilValid("Local data - numbers separated by commas (e.g. 28,30,32) "
                + "or a .json file [" + Config.DEFAULT_DATA_FILE + "]: ", answer -> {
                    String value = answer.isEmpty() ? Config.DEFAULT_DATA_FILE : answer;
                    return value.toLowerCase(Locale.ROOT).endsWith(".json")
                            ? Config.readDataFile(value, baseDir)
                            : Config.parseDataList(value);
                });
        if (data == null) return null;

        String coordinator = askUntilValid("Coordinator address [" + Config.DEFAULT_COORDINATOR + "]: ",
                answer -> Config.checkAddress(answer.isEmpty() ? Config.DEFAULT_COORDINATOR : answer));
        if (coordinator == null) return null;

        out.accept("");
        out.accept("Summary:");
        out.accept("  Name:        " + name);
        out.accept("  Local data:  " + data.stream().map(Interview::format).collect(Collectors.joining(", "))
                + "  (" + data.size() + " samples)");
        out.accept("  Coordinator: " + coordinator);
        String confirm = asker.ask("Register with the coordinator now? [Y/n]: ");
        if (confirm == null) return null;
        confirm = confirm.trim().toLowerCase(Locale.ROOT);
        if (confirm.equals("n") || confirm.equals("no")) return null;
        out.accept("");
        return new Config(name, data, coordinator, Config.DEFAULT_HOST, 0, Config.defaultLogServer(coordinator));
    }

    private <T> T askUntilValid(String question, Check<T> check) {
        while (true) {
            String answer = asker.ask(question);
            if (answer == null) return null;          // input closed (Ctrl+Z / Ctrl+D)
            try {
                return check.apply(answer.trim());
            } catch (ConfigException e) {
                out.accept("  " + e.getMessage() + " - please try again.");
            }
        }
    }

    /** 28.0 -> "28", 2.5 -> "2.5" */
    static String format(double value) {
        return value == Math.rint(value) && Math.abs(value) < 1e15
                ? String.valueOf((long) value)
                : String.valueOf(value);
    }
}
