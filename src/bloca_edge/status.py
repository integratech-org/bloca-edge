import time

from bloca_edge.models import MachineStatus


class StatusTracker:
    def __init__(self, stale_after_s: float = 15) -> None:
        self._stale_after_s = stale_after_s
        self._status = MachineStatus.unknown
        self._at: float | None = None
        self._seen: float | None = None

    @property
    def status(self) -> MachineStatus:
        if self._seen is None or time.monotonic() - self._seen > self._stale_after_s:
            return MachineStatus.unknown
        return self._status

    @property
    def status_at(self) -> float | None:
        return self._at

    def update(self, status: MachineStatus) -> MachineStatus:
        previous = self.status
        self._status = status
        self._at = time.time()
        self._seen = time.monotonic()
        return previous
