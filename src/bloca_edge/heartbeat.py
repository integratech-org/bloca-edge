import asyncio

from bloca_edge.models import Heartbeat, HeartbeatMessage
from bloca_edge.status import StatusTracker
from bloca_edge.ws import WSClient


class HeartbeatSender:
    def __init__(
        self,
        ws: WSClient,
        tracker: StatusTracker,
        interval_s: float,
    ) -> None:
        self._ws = ws
        self._tracker = tracker
        self._interval_s = interval_s

    async def run(self) -> None:
        while True:
            await self._ws.send(
                HeartbeatMessage(
                    payload=Heartbeat(
                        status=self._tracker.status,
                    )
                )
            )
            await asyncio.sleep(self._interval_s)
