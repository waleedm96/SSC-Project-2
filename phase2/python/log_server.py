"""Log Server (Python) - collects the training logs of the federated learning system.

Participants (Node.js, Python, Java) and the coordinator send LogEntry messages (SendLog).
Every entry is stored in a JSON Lines file, so the logs survive a restart.
GetTrainingReport answers: how much training happened, and how much did it improve the model?

Run:
    python log_server.py                     # listens on 127.0.0.1:50052
    python log_server.py --reset             # start with an empty log file
"""

import argparse
import json
import os
import threading
import time
from collections import OrderedDict
from concurrent import futures

import grpc
from google.protobuf import json_format

import federated_learning_pb2 as pb
import federated_learning_pb2_grpc as pb_grpc

ADDRESS = "127.0.0.1:50052"
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "training_logs.jsonl")


def log(message: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] [Log Server] {message}", flush=True)


def event_name(event: int) -> str:
    return pb.LogEvent.Name(event)


# ---------------------------------------------------------------- storage

class LogStore:
    """Keeps all log entries in memory and appends each one to a JSON Lines file."""

    def __init__(self, path: str = LOG_FILE, reset: bool = False):
        self.path = path
        self._lock = threading.Lock()
        self._entries: list = []
        if path:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            if reset and os.path.exists(path):
                os.remove(path)
            self._load()

    def _load(self) -> None:
        if not os.path.exists(self.path):
            return
        with open(self.path, encoding="utf-8") as file:
            for number, line in enumerate(file, start=1):
                if not line.strip():
                    continue
                try:
                    self._entries.append(json_format.ParseDict(json.loads(line), pb.LogEntry()))
                except (ValueError, json_format.ParseError) as error:
                    log(f"skipping broken line {number} in {self.path}: {error}")

    def add(self, entry: pb.LogEntry) -> None:
        with self._lock:
            self._entries.append(entry)
            if self.path:
                line = json.dumps(json_format.MessageToDict(entry, preserving_proto_field_name=True))
                with open(self.path, "a", encoding="utf-8") as file:
                    file.write(line + "\n")

    def all(self) -> list:
        with self._lock:
            return list(self._entries)


# ---------------------------------------------------------------- report

def build_report(entries: list, job_id: str = "") -> pb.TrainingReport:
    """Turns the raw log entries into a summary per job, per round and per participant."""
    selected = [e for e in entries if not job_id or e.job_id == job_id]
    trainings = [e for e in selected if e.event == pb.TRAINING_DONE]

    job_ids = list(OrderedDict.fromkeys(e.job_id for e in selected if e.job_id))
    report = pb.TrainingReport(total_log_entries=len(entries), total_trainings=len(trainings),
                               total_samples_processed=sum(e.num_samples for e in trainings))
    for jid in job_ids:
        report.jobs.append(_job_report(jid, [e for e in selected if e.job_id == jid]))
    return report


def _job_report(job_id: str, entries: list) -> pb.JobReport:
    job = pb.JobReport(job_id=job_id, status="IN PROGRESS")
    trainings = [e for e in entries if e.event == pb.TRAINING_DONE]

    for entry in entries:
        if entry.event == pb.ROUND_AGGREGATED:
            job.rounds.append(pb.RoundSummary(
                round=entry.round,
                global_weight_before=entry.global_weight,
                global_weight_after=entry.local_weight,
                change=entry.local_weight - entry.global_weight,
                participants=sum(1 for t in trainings if t.round == entry.round)))
            job.final_global_weight = entry.local_weight
        elif entry.event == pb.JOB_FINISHED:
            job.status = entry.message or "FINISHED"
            job.final_global_weight = entry.local_weight

    by_participant: "OrderedDict[str, list]" = OrderedDict()
    for training in trainings:
        by_participant.setdefault(training.source_address or training.source, []).append(training)
    for address, items in by_participant.items():
        last = items[-1]
        job.participants.append(pb.ParticipantSummary(
            name=last.source, address=last.source_address, language=last.language,
            rounds_trained=len(items),
            samples_processed=sum(t.num_samples for t in items),
            avg_training_ms=sum(t.duration_ms for t in items) / len(items),
            last_local_weight=last.local_weight,
            avg_update=sum(abs(t.local_weight - t.global_weight) for t in items) / len(items)))
    return job


# ---------------------------------------------------------------- gRPC service

def describe(entry: pb.LogEntry) -> str:
    who = f"{entry.source}" + (f" ({entry.language})" if entry.language else "")
    if entry.event == pb.PARTICIPANT_REGISTERED:
        return f"{who} registered at {entry.source_address}"
    if entry.event == pb.TRAINING_DONE:
        return (f"{who} trained {entry.job_id} round {entry.round}: global {entry.global_weight:g} -> "
                f"local {entry.local_weight:g} ({entry.num_samples} samples, {entry.duration_ms:.2f} ms)")
    if entry.event == pb.ROUND_AGGREGATED:
        return (f"{who}: {entry.job_id} round {entry.round} aggregated, global weight "
                f"{entry.global_weight:g} -> {entry.local_weight:g}")
    if entry.event == pb.JOB_FINISHED:
        return f"{who}: {entry.job_id} {entry.message} - final global weight {entry.local_weight:g}"
    return f"{who}: {event_name(entry.event)} {entry.message}"


class LogServicer(pb_grpc.LogServiceServicer):
    def __init__(self, store: LogStore):
        self._store = store

    def SendLog(self, request, context):
        if not request.source.strip():
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Log entry needs a source")
        if request.event == pb.LOG_EVENT_UNSPECIFIED:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Log entry needs an event")

        entry = pb.LogEntry()
        entry.CopyFrom(request)
        if not entry.timestamp_ms:
            entry.timestamp_ms = int(time.time() * 1000)
        self._store.add(entry)
        log(describe(entry))
        return pb.LogAck(stored=True)

    def GetTrainingReport(self, request, context):
        entries = self._store.all()
        if request.job_id and not any(e.job_id == request.job_id for e in entries):
            context.abort(grpc.StatusCode.NOT_FOUND, f"No logs for job: {request.job_id}")
        return build_report(entries, request.job_id)


def create_server(address: str = ADDRESS, store: LogStore = None) -> grpc.Server:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    pb_grpc.add_LogServiceServicer_to_server(LogServicer(store if store is not None else LogStore()), server)
    if server.add_insecure_port(address) == 0:
        raise RuntimeError(f"Cannot listen on {address} (port already in use?)")
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description="Log Server of the federated learning framework.")
    parser.add_argument("-a", "--address", default=ADDRESS,
                        help=f"host:port to listen on (default {ADDRESS} = this computer only; "
                             f"use 0.0.0.0:50052 so participants on other computers can send logs)")
    parser.add_argument("--file", default=LOG_FILE, help="where the logs are stored (JSON Lines)")
    parser.add_argument("--reset", action="store_true", help="delete the stored logs before starting")
    args = parser.parse_args()

    store = LogStore(args.file, reset=args.reset)
    server = create_server(args.address, store)
    server.start()
    log(f"Log Service started on {args.address} - {len(store.all())} stored log entries in {store.path} "
        f"(Ctrl+C to stop)")
    if args.address.startswith("0.0.0.0:"):
        from coordinator_server import network_ip
        log(f"Other computers send logs to {network_ip()}:{args.address.split(':')[1]}")
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        log("Stopping")
        server.stop(grace=0)


if __name__ == "__main__":
    main()
