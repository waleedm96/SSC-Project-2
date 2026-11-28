"""Client of the Log Service, used by the coordinator and by Participant B.

Logs are sent in the background: a slow or stopped log server never blocks or breaks training.
"""

import os
import sys
import threading
import time
from concurrent import futures

import grpc

import federated_learning_pb2 as pb
import federated_learning_pb2_grpc as pb_grpc

DEFAULT_LOG_SERVER = os.environ.get("LOG_SERVER_ADDRESS", "127.0.0.1:50052")
SEND_TIMEOUT_S = 2.0


class LogClient:
    def __init__(self, address: str = DEFAULT_LOG_SERVER, source: str = "", language: str = "Python",
                 warn=None):
        self.address = address
        self._source = source
        self._language = language
        self._warn = warn or (lambda message: print(f"WARN: {message}", file=sys.stderr, flush=True))
        self._channel = grpc.insecure_channel(address)
        self._stub = pb_grpc.LogServiceStub(self._channel)
        self._pool = futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="log-sender")
        self._lock = threading.Lock()
        self._reachable = True

    def send(self, event: int, **fields) -> futures.Future:
        """Sends one LogEntry in the background. Fields are LogEntry fields (job_id, round, ...)."""
        entry = pb.LogEntry(source=fields.pop("source", self._source),
                            language=fields.pop("language", self._language),
                            event=event, timestamp_ms=int(time.time() * 1000), **fields)
        return self._pool.submit(self._send_now, entry)

    def _send_now(self, entry: pb.LogEntry) -> bool:
        try:
            self._stub.SendLog(entry, timeout=SEND_TIMEOUT_S)
        except grpc.RpcError as error:
            with self._lock:
                first_failure, self._reachable = self._reachable, False
            if first_failure:   # warn once, not for every log line
                self._warn(f"log server at {self.address} not reachable ({error.code().name}) "
                           f"- training continues without logs")
            return False
        with self._lock:
            was_down, self._reachable = not self._reachable, True
        if was_down:
            self._warn(f"log server at {self.address} reachable again")
        return True

    def get_report(self, job_id: str = "", timeout_s: float = 5.0) -> pb.TrainingReport:
        return self._stub.GetTrainingReport(pb.TrainingReportRequest(job_id=job_id), timeout=timeout_s)

    def close(self, wait: bool = True) -> None:
        """Sends the remaining logs (when wait=True) and closes the connection."""
        self._pool.shutdown(wait=wait)
        self._channel.close()
