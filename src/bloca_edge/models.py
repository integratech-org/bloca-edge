from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ============================================================
# TELEMETRY
# ============================================================
class PhaseEnum(StrEnum):
    heating = "heating"
    compression = "compression"
    cooling = "cooling"


class Telemetry(BaseModel):
    model_config = ConfigDict(extra="ignore")

    seq: int = Field(ge=0)
    phase: PhaseEnum
    phase_elapsed_s: int = Field(ge=0)
    temp_c: float
    power_kw: float
    pressure_mpa: float
    height_cm: float


class TelemetryMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: Literal["telemetry"] = "telemetry"
    payload: Telemetry


# ============================================================
# MACHINE STATUS & HEARTBEAT
# ============================================================
class MachineStatus(StrEnum):
    idle = "idle"
    running = "running"
    done = "done"
    fault = "fault"
    unknown = "unknown"  # edge-only: no fresh report from the ESP32


class Status(BaseModel):
    model_config = ConfigDict(extra="ignore")

    status: MachineStatus


class Heartbeat(BaseModel):
    model_config = ConfigDict(extra="ignore")

    status: MachineStatus


class HeartbeatMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: Literal["heartbeat"] = "heartbeat"
    payload: Heartbeat


# ============================================================
# ML INPUTS & RESULTS
# ============================================================
class StrengthInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    ldpe_pct: float = Field(ge=0, le=100)
    readings: list[Telemetry] = Field(min_length=1)


class StrengthResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    strength_mpa: float
    model_version: str


class SurfaceResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    surface_ok: bool
    score: float
    model_version: str


# ============================================================
# MACHINE COMMANDS
# ============================================================
LDPE_RATIO = {30.0, 40.0, 50.0, 60.0, 70.0, 80.0}


class StartCommand(BaseModel):
    model_config = ConfigDict(extra="ignore")

    command_id: str
    type: Literal["start"] = "start"
    ldpe_pct: float

    @field_validator("ldpe_pct")
    @classmethod
    def validate_ldpe_pct(cls, v: float) -> float:
        if v not in LDPE_RATIO:
            raise ValueError(f"ldpe_pct must be one of {LDPE_RATIO}")
        return v


class StopCommand(BaseModel):
    model_config = ConfigDict(extra="ignore")

    command_id: str
    type: Literal["stop"] = "stop"


class CommandAck(BaseModel):
    model_config = ConfigDict(extra="ignore")

    command_id: str
    success: bool
    message: str | None = None


class CommandAckMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: Literal["command_ack"] = "command_ack"
    payload: CommandAck
