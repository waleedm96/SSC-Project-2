package com.ssc.federated.participant;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

/** The participant's settings, read from the command line (or from the interactive setup). */
public record Config(String name, List<Double> data, String coordinator, String host, int port, String logServer) {

    public static final String DEFAULT_NAME = "Participant C";          // this Java program is Participant C
    public static final String DEFAULT_DATA_FILE = "data/participant-c.json";
    /** auto = this computer's network IP when the coordinator is on another computer. */
    public static final String DEFAULT_HOST = "auto";
    public static final String DEFAULT_COORDINATOR =
            System.getenv().getOrDefault("COORDINATOR_ADDRESS", "127.0.0.1:50051");
    public static final int LOG_SERVER_PORT = 50052;

    /** LOG_SERVER_ADDRESS if set, otherwise the coordinator's computer on port 50052. */
    public static String defaultLogServer(String coordinator) {
        String fromEnv = System.getenv("LOG_SERVER_ADDRESS");
        if (fromEnv != null && !fromEnv.isBlank()) return fromEnv;
        return coordinator.substring(0, coordinator.lastIndexOf(':')) + ":" + LOG_SERVER_PORT;
    }

    private static final Pattern ADDRESS = Pattern.compile("^[^\\s:]+:\\d+$");

    public static final String USAGE = String.join(System.lineSeparator(),
            "Usage:",
            "  java -jar target/participant-c.jar                (no options: interactive setup)",
            "  java -jar target/participant-c.jar [options]",
            "",
            "Options:",
            "  -n, --name <name>          participant name (default \"" + DEFAULT_NAME + "\")",
            "  -d, --data <list>          local data as comma-separated numbers, e.g. 28,30,32",
            "  -f, --data-file <file>     local data as a JSON array file (default " + DEFAULT_DATA_FILE + ")",
            "  -c, --coordinator <addr>   coordinator host:port (default " + DEFAULT_COORDINATOR
                    + ", env COORDINATOR_ADDRESS)",
            "      --host <ip>            IP the coordinator uses to reach this participant",
            "                             (default auto = this computer's network IP when the coordinator is remote)",
            "  -p, --port <port>          port of this participant's service (default 0 = any free port)",
            "  -l, --log-server <addr>    log server host:port, or \"none\" to turn logging off",
            "                             (default: the coordinator's computer, port " + LOG_SERVER_PORT
                    + "; env LOG_SERVER_ADDRESS)",
            "  -h, --help                 show this help");

    public Config {
        data = List.copyOf(data);
    }

    /** Parses the command-line options. Paths of data files are relative to baseDir. */
    public static Config fromArgs(String[] args, Path baseDir) throws ConfigException {
        String name = DEFAULT_NAME;
        String dataText = null;
        String dataFile = null;
        String coordinator = DEFAULT_COORDINATOR;
        String host = DEFAULT_HOST;
        int port = 0;
        String logServer = null;

        for (int i = 0; i < args.length; i++) {
            String option = args[i];
            switch (option) {
                case "-n", "--name" -> name = value(args, ++i, option).trim();
                case "-d", "--data" -> dataText = value(args, ++i, option);
                case "-f", "--data-file" -> dataFile = value(args, ++i, option);
                case "-c", "--coordinator" -> coordinator = value(args, ++i, option);
                case "--host" -> host = value(args, ++i, option);
                case "-p", "--port" -> port = parsePort(value(args, ++i, option));
                case "-l", "--log-server" -> logServer = value(args, ++i, option).trim();
                default -> throw new ConfigException("Unknown option: " + option);
            }
        }
        if (name.isEmpty()) throw new ConfigException("--name cannot be empty");
        if (dataText != null && dataFile != null) {
            throw new ConfigException("Use either --data or --data-file, not both");
        }
        List<Double> data = dataText != null
                ? parseDataList(dataText)
                : readDataFile(dataFile != null ? dataFile : DEFAULT_DATA_FILE, baseDir);
        if (logServer == null) logServer = defaultLogServer(checkAddress(coordinator));
        if (logServer.equalsIgnoreCase("none")) logServer = "";
        else checkAddress(logServer);
        return new Config(name, data, checkAddress(coordinator), host, port, logServer);
    }

    private static String value(String[] args, int index, String option) throws ConfigException {
        if (index >= args.length) throw new ConfigException(option + " needs a value");
        return args[index];
    }

    static int parsePort(String text) throws ConfigException {
        try {
            int port = Integer.parseInt(text.trim());
            if (port >= 0 && port <= 65535) return port;
        } catch (NumberFormatException ignored) {
            // fall through to the error below
        }
        throw new ConfigException("--port must be a whole number between 0 and 65535, got \"" + text + "\"");
    }

    public static String checkAddress(String address) throws ConfigException {
        if (!ADDRESS.matcher(address).matches()) {
            throw new ConfigException("\"" + address + "\" is not a host:port address");
        }
        return address;
    }

    /** "28, 30,32" -> [28.0, 30.0, 32.0] */
    public static List<Double> parseDataList(String text) throws ConfigException {
        return parseNumbers(text.split(",", -1), "--data");
    }

    /** Reads a JSON array of numbers, e.g. [28, 30, 32]. */
    public static List<Double> readDataFile(String file, Path baseDir) throws ConfigException {
        Path path = baseDir.resolve(file).normalize();
        String content;
        try {
            content = Files.readString(path, StandardCharsets.UTF_8).strip();
        } catch (IOException e) {
            throw new ConfigException("Cannot read data file " + path + ": " + e.getMessage());
        }
        if (content.startsWith("﻿")) content = content.substring(1).strip();   // UTF-8 BOM
        if (!content.startsWith("[") || !content.endsWith("]")) {
            throw new ConfigException("Data file " + path + " must contain a JSON array of numbers, e.g. [28, 30, 32]");
        }
        String inside = content.substring(1, content.length() - 1).strip();
        if (inside.isEmpty()) {
            throw new ConfigException("Local data from " + path + " must be a non-empty list of numbers");
        }
        return parseNumbers(inside.split(",", -1), path.toString());
    }

    private static List<Double> parseNumbers(String[] parts, String source) throws ConfigException {
        List<Double> numbers = new ArrayList<>();
        for (String part : parts) {
            String text = part.strip();
            if (text.isEmpty()) {
                throw new ConfigException("Local data from " + source + " contains an empty value (check the commas)");
            }
            double value;
            try {
                value = Double.parseDouble(text);
            } catch (NumberFormatException e) {
                throw new ConfigException("Local data from " + source + " contains a value that is not a number: " + text);
            }
            if (!Double.isFinite(value)) {
                throw new ConfigException("Local data from " + source + " contains a value that is not a finite number: " + text);
            }
            numbers.add(value);
        }
        if (numbers.isEmpty()) {
            throw new ConfigException("Local data from " + source + " must be a non-empty list of numbers");
        }
        return numbers;
    }
}
