package com.ssc.federated.participant;

/** Invalid user input or settings; the message is meant for the user. */
public class ConfigException extends Exception {
    public ConfigException(String message) {
        super(message);
    }
}
