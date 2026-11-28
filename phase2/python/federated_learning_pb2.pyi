from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class JobStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    JOB_STATUS_UNSPECIFIED: _ClassVar[JobStatus]
    CREATED: _ClassVar[JobStatus]
    RUNNING: _ClassVar[JobStatus]
    COMPLETED: _ClassVar[JobStatus]
    FAILED: _ClassVar[JobStatus]

class LogEvent(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    LOG_EVENT_UNSPECIFIED: _ClassVar[LogEvent]
    PARTICIPANT_REGISTERED: _ClassVar[LogEvent]
    TRAINING_DONE: _ClassVar[LogEvent]
    ROUND_AGGREGATED: _ClassVar[LogEvent]
    JOB_FINISHED: _ClassVar[LogEvent]
JOB_STATUS_UNSPECIFIED: JobStatus
CREATED: JobStatus
RUNNING: JobStatus
COMPLETED: JobStatus
FAILED: JobStatus
LOG_EVENT_UNSPECIFIED: LogEvent
PARTICIPANT_REGISTERED: LogEvent
TRAINING_DONE: LogEvent
ROUND_AGGREGATED: LogEvent
JOB_FINISHED: LogEvent

class TrainingConfig(_message.Message):
    __slots__ = ("num_rounds", "initial_weight")
    NUM_ROUNDS_FIELD_NUMBER: _ClassVar[int]
    INITIAL_WEIGHT_FIELD_NUMBER: _ClassVar[int]
    num_rounds: int
    initial_weight: float
    def __init__(self, num_rounds: _Optional[int] = ..., initial_weight: _Optional[float] = ...) -> None: ...

class TrainingTask(_message.Message):
    __slots__ = ("job_id", "round", "global_weight", "config")
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    ROUND_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_WEIGHT_FIELD_NUMBER: _ClassVar[int]
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    round: int
    global_weight: float
    config: TrainingConfig
    def __init__(self, job_id: _Optional[str] = ..., round: _Optional[int] = ..., global_weight: _Optional[float] = ..., config: _Optional[_Union[TrainingConfig, _Mapping]] = ...) -> None: ...

class TrainingResult(_message.Message):
    __slots__ = ("job_id", "participant_id", "round", "local_weight", "num_samples")
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    PARTICIPANT_ID_FIELD_NUMBER: _ClassVar[int]
    ROUND_FIELD_NUMBER: _ClassVar[int]
    LOCAL_WEIGHT_FIELD_NUMBER: _ClassVar[int]
    NUM_SAMPLES_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    participant_id: str
    round: int
    local_weight: float
    num_samples: int
    def __init__(self, job_id: _Optional[str] = ..., participant_id: _Optional[str] = ..., round: _Optional[int] = ..., local_weight: _Optional[float] = ..., num_samples: _Optional[int] = ...) -> None: ...

class TrainingJob(_message.Message):
    __slots__ = ("job_id", "config", "participant_ids", "status", "current_round", "global_weight", "results")
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    PARTICIPANT_IDS_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    CURRENT_ROUND_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_WEIGHT_FIELD_NUMBER: _ClassVar[int]
    RESULTS_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    config: TrainingConfig
    participant_ids: _containers.RepeatedScalarFieldContainer[str]
    status: JobStatus
    current_round: int
    global_weight: float
    results: _containers.RepeatedCompositeFieldContainer[TrainingResult]
    def __init__(self, job_id: _Optional[str] = ..., config: _Optional[_Union[TrainingConfig, _Mapping]] = ..., participant_ids: _Optional[_Iterable[str]] = ..., status: _Optional[_Union[JobStatus, str]] = ..., current_round: _Optional[int] = ..., global_weight: _Optional[float] = ..., results: _Optional[_Iterable[_Union[TrainingResult, _Mapping]]] = ...) -> None: ...

class ParticipantInfo(_message.Message):
    __slots__ = ("participant_ip_addr", "name")
    PARTICIPANT_IP_ADDR_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    participant_ip_addr: str
    name: str
    def __init__(self, participant_ip_addr: _Optional[str] = ..., name: _Optional[str] = ...) -> None: ...

class RegisterParticipantRequest(_message.Message):
    __slots__ = ("participant_ip_addr", "name")
    PARTICIPANT_IP_ADDR_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    participant_ip_addr: str
    name: str
    def __init__(self, participant_ip_addr: _Optional[str] = ..., name: _Optional[str] = ...) -> None: ...

class RegisterParticipantReply(_message.Message):
    __slots__ = ("participant_ip_addr",)
    PARTICIPANT_IP_ADDR_FIELD_NUMBER: _ClassVar[int]
    participant_ip_addr: str
    def __init__(self, participant_ip_addr: _Optional[str] = ...) -> None: ...

class TrainingTaskRequest(_message.Message):
    __slots__ = ("task",)
    TASK_FIELD_NUMBER: _ClassVar[int]
    task: TrainingTask
    def __init__(self, task: _Optional[_Union[TrainingTask, _Mapping]] = ...) -> None: ...

class ListParticipantsRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ListParticipantsReply(_message.Message):
    __slots__ = ("participants",)
    PARTICIPANTS_FIELD_NUMBER: _ClassVar[int]
    participants: _containers.RepeatedCompositeFieldContainer[ParticipantInfo]
    def __init__(self, participants: _Optional[_Iterable[_Union[ParticipantInfo, _Mapping]]] = ...) -> None: ...

class CreateJobRequest(_message.Message):
    __slots__ = ("config",)
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    config: TrainingConfig
    def __init__(self, config: _Optional[_Union[TrainingConfig, _Mapping]] = ...) -> None: ...

class CreateJobReply(_message.Message):
    __slots__ = ("job_id",)
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    def __init__(self, job_id: _Optional[str] = ...) -> None: ...

class StartTrainingRequest(_message.Message):
    __slots__ = ("job_id",)
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    def __init__(self, job_id: _Optional[str] = ...) -> None: ...

class StartTrainingReply(_message.Message):
    __slots__ = ("started", "message")
    STARTED_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    started: bool
    message: str
    def __init__(self, started: _Optional[bool] = ..., message: _Optional[str] = ...) -> None: ...

class TrainingStatusRequest(_message.Message):
    __slots__ = ("job_id",)
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    def __init__(self, job_id: _Optional[str] = ...) -> None: ...

class LogEntry(_message.Message):
    __slots__ = ("source", "source_address", "language", "event", "job_id", "round", "global_weight", "local_weight", "num_samples", "duration_ms", "message", "timestamp_ms")
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    SOURCE_ADDRESS_FIELD_NUMBER: _ClassVar[int]
    LANGUAGE_FIELD_NUMBER: _ClassVar[int]
    EVENT_FIELD_NUMBER: _ClassVar[int]
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    ROUND_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_WEIGHT_FIELD_NUMBER: _ClassVar[int]
    LOCAL_WEIGHT_FIELD_NUMBER: _ClassVar[int]
    NUM_SAMPLES_FIELD_NUMBER: _ClassVar[int]
    DURATION_MS_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    TIMESTAMP_MS_FIELD_NUMBER: _ClassVar[int]
    source: str
    source_address: str
    language: str
    event: LogEvent
    job_id: str
    round: int
    global_weight: float
    local_weight: float
    num_samples: int
    duration_ms: float
    message: str
    timestamp_ms: int
    def __init__(self, source: _Optional[str] = ..., source_address: _Optional[str] = ..., language: _Optional[str] = ..., event: _Optional[_Union[LogEvent, str]] = ..., job_id: _Optional[str] = ..., round: _Optional[int] = ..., global_weight: _Optional[float] = ..., local_weight: _Optional[float] = ..., num_samples: _Optional[int] = ..., duration_ms: _Optional[float] = ..., message: _Optional[str] = ..., timestamp_ms: _Optional[int] = ...) -> None: ...

class LogAck(_message.Message):
    __slots__ = ("stored",)
    STORED_FIELD_NUMBER: _ClassVar[int]
    stored: bool
    def __init__(self, stored: _Optional[bool] = ...) -> None: ...

class TrainingReportRequest(_message.Message):
    __slots__ = ("job_id",)
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    def __init__(self, job_id: _Optional[str] = ...) -> None: ...

class RoundSummary(_message.Message):
    __slots__ = ("round", "global_weight_before", "global_weight_after", "change", "participants")
    ROUND_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_WEIGHT_BEFORE_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_WEIGHT_AFTER_FIELD_NUMBER: _ClassVar[int]
    CHANGE_FIELD_NUMBER: _ClassVar[int]
    PARTICIPANTS_FIELD_NUMBER: _ClassVar[int]
    round: int
    global_weight_before: float
    global_weight_after: float
    change: float
    participants: int
    def __init__(self, round: _Optional[int] = ..., global_weight_before: _Optional[float] = ..., global_weight_after: _Optional[float] = ..., change: _Optional[float] = ..., participants: _Optional[int] = ...) -> None: ...

class ParticipantSummary(_message.Message):
    __slots__ = ("name", "address", "language", "rounds_trained", "samples_processed", "avg_training_ms", "last_local_weight", "avg_update")
    NAME_FIELD_NUMBER: _ClassVar[int]
    ADDRESS_FIELD_NUMBER: _ClassVar[int]
    LANGUAGE_FIELD_NUMBER: _ClassVar[int]
    ROUNDS_TRAINED_FIELD_NUMBER: _ClassVar[int]
    SAMPLES_PROCESSED_FIELD_NUMBER: _ClassVar[int]
    AVG_TRAINING_MS_FIELD_NUMBER: _ClassVar[int]
    LAST_LOCAL_WEIGHT_FIELD_NUMBER: _ClassVar[int]
    AVG_UPDATE_FIELD_NUMBER: _ClassVar[int]
    name: str
    address: str
    language: str
    rounds_trained: int
    samples_processed: int
    avg_training_ms: float
    last_local_weight: float
    avg_update: float
    def __init__(self, name: _Optional[str] = ..., address: _Optional[str] = ..., language: _Optional[str] = ..., rounds_trained: _Optional[int] = ..., samples_processed: _Optional[int] = ..., avg_training_ms: _Optional[float] = ..., last_local_weight: _Optional[float] = ..., avg_update: _Optional[float] = ...) -> None: ...

class JobReport(_message.Message):
    __slots__ = ("job_id", "status", "final_global_weight", "rounds", "participants")
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    FINAL_GLOBAL_WEIGHT_FIELD_NUMBER: _ClassVar[int]
    ROUNDS_FIELD_NUMBER: _ClassVar[int]
    PARTICIPANTS_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    status: str
    final_global_weight: float
    rounds: _containers.RepeatedCompositeFieldContainer[RoundSummary]
    participants: _containers.RepeatedCompositeFieldContainer[ParticipantSummary]
    def __init__(self, job_id: _Optional[str] = ..., status: _Optional[str] = ..., final_global_weight: _Optional[float] = ..., rounds: _Optional[_Iterable[_Union[RoundSummary, _Mapping]]] = ..., participants: _Optional[_Iterable[_Union[ParticipantSummary, _Mapping]]] = ...) -> None: ...

class TrainingReport(_message.Message):
    __slots__ = ("total_log_entries", "total_trainings", "total_samples_processed", "jobs")
    TOTAL_LOG_ENTRIES_FIELD_NUMBER: _ClassVar[int]
    TOTAL_TRAININGS_FIELD_NUMBER: _ClassVar[int]
    TOTAL_SAMPLES_PROCESSED_FIELD_NUMBER: _ClassVar[int]
    JOBS_FIELD_NUMBER: _ClassVar[int]
    total_log_entries: int
    total_trainings: int
    total_samples_processed: int
    jobs: _containers.RepeatedCompositeFieldContainer[JobReport]
    def __init__(self, total_log_entries: _Optional[int] = ..., total_trainings: _Optional[int] = ..., total_samples_processed: _Optional[int] = ..., jobs: _Optional[_Iterable[_Union[JobReport, _Mapping]]] = ...) -> None: ...
