package com.ssc.federated.participant;

import com.ssc.federated.TrainingTask;

import java.util.List;

/** Local training. The data is kept inside this object and never sent anywhere. */
public class LocalTrainer {

    /** What leaves the participant: the local weight and how many samples produced it. */
    public record Result(double localWeight, int numSamples) { }

    private final List<Double> data;

    public LocalTrainer(List<Double> data) {
        if (data == null || data.isEmpty()) {
            throw new IllegalArgumentException("LocalTrainer needs a non-empty list of numbers");
        }
        this.data = List.copyOf(data);
    }

    public int numSamples() {
        return data.size();
    }

    /**
     * Simulated training (same as Phase 1): the local model is the mean of the local data.
     * The task is received so a real model could start from task.getGlobalWeight().
     */
    public Result train(TrainingTask task) {
        double sum = 0;
        for (double value : data) sum += value;
        return new Result(sum / data.size(), data.size());
    }
}
