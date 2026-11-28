package com.ssc.federated.participant;

import com.ssc.federated.LogEvent;
import com.ssc.federated.ParticipantServiceGrpc;
import com.ssc.federated.TrainingResult;
import com.ssc.federated.TrainingTask;
import com.ssc.federated.TrainingTaskRequest;
import io.grpc.Status;
import io.grpc.stub.StreamObserver;

import java.util.concurrent.atomic.AtomicInteger;

/** The ParticipantService: the coordinator calls SendTrainingTask once per round. */
public class TrainingService extends ParticipantServiceGrpc.ParticipantServiceImplBase {

    private final LocalTrainer trainer;
    private final Log log;
    private final LogSender logSender;          // sends training logs to the log server (may be null)
    private final AtomicInteger roundsTrained = new AtomicInteger();
    private volatile String address = "";

    public TrainingService(LocalTrainer trainer, Log log, LogSender logSender) {
        this.trainer = trainer;
        this.log = log;
        this.logSender = logSender;
    }

    void setAddress(String address) {
        this.address = address;
    }

    public int roundsTrained() {
        return roundsTrained.get();
    }

    @Override
    public void sendTrainingTask(TrainingTaskRequest request, StreamObserver<TrainingResult> responseObserver) {
        TrainingTask task = request.getTask();
        if (task.getJobId().isEmpty() || task.getRound() < 1) {
            responseObserver.onError(Status.INVALID_ARGUMENT
                    .withDescription("Task must have a job_id and a round >= 1").asRuntimeException());
            return;
        }

        log.info("received " + task.getJobId() + " round " + task.getRound()
                + " (global weight = " + task.getGlobalWeight() + ")");
        long started = System.nanoTime();
        LocalTrainer.Result result = trainer.train(task);
        double durationMs = (System.nanoTime() - started) / 1e6;
        roundsTrained.incrementAndGet();
        log.info("trained on " + result.numSamples() + " samples -> local weight = " + result.localWeight());
        if (logSender != null) {
            logSender.send(LogEvent.TRAINING_DONE, entry -> entry
                    .setSourceAddress(address)
                    .setJobId(task.getJobId())
                    .setRound(task.getRound())
                    .setGlobalWeight(task.getGlobalWeight())
                    .setLocalWeight(result.localWeight())
                    .setNumSamples(result.numSamples())
                    .setDurationMs(durationMs));
        }

        // only the result leaves the participant, never the data
        responseObserver.onNext(TrainingResult.newBuilder()
                .setJobId(task.getJobId())
                .setParticipantId(address)
                .setRound(task.getRound())
                .setLocalWeight(result.localWeight())
                .setNumSamples(result.numSamples())
                .build());
        responseObserver.onCompleted();
    }
}
