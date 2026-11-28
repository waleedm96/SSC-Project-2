package com.ssc.federated.participant;

import java.time.LocalTime;
import java.time.format.DateTimeFormatter;

/** Log lines with the time and the participant name, like participants A and B. */
public class Log {
    private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("HH:mm:ss");
    private final String name;

    public Log(String name) {
        this.name = name;
    }

    private String line(String level, String message) {
        String prefix = level.isEmpty() ? "" : level + ": ";
        return "[" + LocalTime.now().format(TIME) + "] [" + name + "] " + prefix + message;
    }

    public void info(String message) {
        System.out.println(line("", message));
        System.out.flush();
    }

    public void warn(String message) {
        System.err.println(line("WARN", message));
        System.err.flush();
    }

    public void error(String message) {
        System.err.println(line("ERROR", message));
        System.err.flush();
    }

    /** A logger that prints nothing (used by the tests). */
    public static Log quiet() {
        return new Log("") {
            @Override public void info(String message) { }
            @Override public void warn(String message) { }
            @Override public void error(String message) { }
        };
    }
}
