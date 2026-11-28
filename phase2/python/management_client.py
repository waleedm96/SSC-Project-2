"""Management Client (CLI)"""
import sys
import grpc

import federated_learning_pb2 as pb
import federated_learning_pb2_grpc as pb_grpc

DEFAULT_ADDRESS = "127.0.0.1:50051"
DEFAULT_LOG_SERVER = "127.0.0.1:50052"
TIMEOUT_SECONDS = 5.0


class CoordinatorClient:
    """gRPC wrapper for the CoordinatorService."""

    def __init__(self, address: str = DEFAULT_ADDRESS):
        self.address = address
        self._channel = grpc.insecure_channel(address)
        self._stub = pb_grpc.CoordinatorServiceStub(self._channel)

    def close(self) -> None:
        self._channel.close()

    def list_participants(self) -> list:
        request = pb.ListParticipantsRequest()
        reply = self._stub.ListParticipants(request, timeout=TIMEOUT_SECONDS)
        return list(reply.participants)

    def create_job(self, num_rounds: int, initial_weight: float) -> str:
        config = pb.TrainingConfig(
            num_rounds=num_rounds,
            initial_weight=initial_weight,
        )
        request = pb.CreateJobRequest(config=config)
        reply = self._stub.CreateJob(request, timeout=TIMEOUT_SECONDS)
        return reply.job_id

    def start_training(self, job_id: str) -> tuple[bool, str]:
        request = pb.StartTrainingRequest(job_id=job_id)
        reply = self._stub.StartTraining(request, timeout=TIMEOUT_SECONDS)
        return reply.started, reply.message
    def get_training_status(self, job_id: str) -> pb.TrainingJob:
        request = pb.TrainingStatusRequest(job_id=job_id)
        return self._stub.GetTrainingStatus(request, timeout=TIMEOUT_SECONDS)


def handle_rpc_error(err: grpc.RpcError) -> None:
    print(f"[gRPC Error] {err.code().name}: {err.details()}")

def print_job(job: pb.TrainingJob) -> None:
    status_name = pb.JobStatus.Name(job.status)
    print(f"\n--- Job {job.job_id} ---")
    print(f"  Status        : {status_name}")
    print(f"  Round         : {job.current_round} / {job.config.num_rounds}")
    print(f"  Initial weight: {job.config.initial_weight}")
    print(f"  Global weight : {job.global_weight}")
    print(f"  Participants  : {', '.join(job.participant_ids)}")

    if not job.results:
        print("  Results       : (none yet)")
    else:
        print("  Results:")
        print(f"    {'Round':<7} {'Participant':<13} {'Local Weight':<14} {'Samples':<8}")
        for r in job.results:
            print(
                f"    {r.round:<7} {r.participant_id:<13} "
                f"{r.local_weight:<14.4f} {r.num_samples:<8}"
            )

def get_training_report(log_server: str, job_id: str = "") -> pb.TrainingReport:
    """Asks the log server how much training happened (empty job_id = all jobs)."""
    with grpc.insecure_channel(log_server) as channel:
        stub = pb_grpc.LogServiceStub(channel)
        return stub.GetTrainingReport(pb.TrainingReportRequest(job_id=job_id), timeout=TIMEOUT_SECONDS)


def print_report(report: pb.TrainingReport) -> None:
    print("\n=== Training report (from the log server) ===")
    print(f"  Log entries stored : {report.total_log_entries}")
    print(f"  Trainings done     : {report.total_trainings}")
    print(f"  Samples processed  : {report.total_samples_processed}")
    if not report.jobs:
        print("  No training logged yet.")
    for job in report.jobs:
        print(f"\n--- {job.job_id} ({job.status}) - final global weight {job.final_global_weight:.4f}")
        if job.rounds:
            print("  Rounds (how much each round moved the global weight):")
            print(f"    {'Round':<7} {'Before':<10} {'After':<10} {'Change':<10} {'Participants'}")
            for r in job.rounds:
                print(f"    {r.round:<7} {r.global_weight_before:<10.4f} {r.global_weight_after:<10.4f} "
                      f"{r.change:<+10.4f} {r.participants}")
            first, last = job.rounds[0], job.rounds[-1]
            print(f"  Improvement: {first.global_weight_before:.4f} -> {last.global_weight_after:.4f} "
                  f"({last.global_weight_after - first.global_weight_before:+.4f}) in {len(job.rounds)} round(s)")
            if len(job.rounds) > 1 and abs(last.change) < 1e-9:
                print("  The last round did not change the global weight -> the model has converged.")
        if job.participants:
            print("  Participants:")
            print(f"    {'Name':<16} {'Language':<9} {'Rounds':<7} {'Samples':<8} {'Avg ms':<8} "
                  f"{'Last weight':<12} {'Avg update'}")
            for p in job.participants:
                print(f"    {p.name:<16} {p.language:<9} {p.rounds_trained:<7} {p.samples_processed:<8} "
                      f"{p.avg_training_ms:<8.3f} {p.last_local_weight:<12.4f} {p.avg_update:.4f}")
            print("    (Avg update = how far the participant's local weight was from the global weight it received)")


def prompt_job_id(last_job_id: str | None) -> str:
    hint = f" (Enter for {last_job_id})" if last_job_id else ""
    value = input(f"Job ID{hint}: ").strip()
    return value or (last_job_id or "")


def main() -> None:
    address = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_ADDRESS
    log_server = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_LOG_SERVER
    client = CoordinatorClient(address)
    last_job_id: str | None = None
    print(f"Connected to Coordinator at {address} (log server at {log_server})")

    try:
        while True:
            print("\n=== Federated Learning Management CLI ===")
            print("1. List registered participants")
            print("2. Create a training job")
            print("3. Start a training job")
            print("4. Check job status & results")
            print("5. Show training report (log server)")
            print("0. Exit")
            choice = input("Select an option: ").strip()

            try:
                if choice == "1":
                    participants = client.list_participants()
                    if not participants:
                        print("No participants registered yet.")
                    else:
                        print(f"\nRegistered participants ({len(participants)}):")
                        for p in participants:
                            print(f"  - {p.participant_ip_addr}: {p.name}")

                elif choice == "2":
                    try:
                        num_rounds = int(input("Number of rounds (default 1): ").strip() or "1")
                        initial_weight = float(input("Initial global weight (default 0.0): ").strip() or "0.0")
                    except ValueError:
                        print("Invalid number format. Please enter integers/floats.")
                        continue
                    last_job_id = client.create_job(num_rounds, initial_weight)
                    print(f"Created job: {last_job_id}")

                elif choice == "3":
                    job_id = prompt_job_id(last_job_id)
                    if not job_id:
                        print("Job ID cannot be empty.")
                        continue
                    started, message = client.start_training(job_id)
                    print(f"StartTraining -> started={started}, message='{message}'")
                    last_job_id = job_id

                elif choice == "4":
                    job_id = prompt_job_id(last_job_id)
                    if not job_id:
                        print("Job ID cannot be empty.")
                        continue
                    job = client.get_training_status(job_id)
                    print_job(job)
                    last_job_id = job_id

                elif choice == "5":
                    hint = f" (Enter for {last_job_id}, 'all' for every job)" if last_job_id else " (Enter for all jobs)"
                    value = input(f"Job ID{hint}: ").strip()
                    job_id = "" if value.lower() == "all" else (value or last_job_id or "")
                    print_report(get_training_report(log_server, job_id))

                elif choice == "0":
                    print("Bye!")
                    break
                else:
                    print("Invalid choice. Please try again.")

            except grpc.RpcError as err:
                handle_rpc_error(err)
    except KeyboardInterrupt:
        print("\nInterrupted. Closing client...")
    finally:
        client.close()


if __name__ == "__main__":
    main()
