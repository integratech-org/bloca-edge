import asyncio
import logging

from bloca_edge.models import MachineStatus
from bloca_edge.status import StatusTracker

logger = logging.getLogger(__name__)


class StatusMonitor:
    def __init__(self, tracker: StatusTracker) -> None:
        self._tracker = tracker

    async def run(self) -> None:

        last = MachineStatus.unknown
        while True:
            current = self._tracker.status
            if current != last:
                logger.info("status: %s -> %s", last, current)
                last = current
            await asyncio.sleep(1)  # Check status every second
