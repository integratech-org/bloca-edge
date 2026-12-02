from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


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
