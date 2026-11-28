import logging

from pydantic import ValidationError

from bloca_edge.batch import BatchManager
from bloca_edge.models import Status, Telemetry, TelemetryMessage
from bloca_edge.status import StatusTracker
from bloca_edge.store import Store
from bloca_edge.ws import WSClient

logger = logging.getLogger(__name__)


class Handlers:
    def __init__(
        self,
        store: Store,
        tracker: StatusTracker,
        batch: BatchManager,
        ws: WSClient,
    ) -> None:
        self._store = store
        self._tracker = tracker
        self._batch = batch
        self._ws = ws

    async def handle_status(self, payload: bytes) -> None:
        try:
            msg = Status.model_validate_json(payload)
        except ValidationError as exc:
            logger.error("Invalid status data: %s", exc)
            return

        previous = self._tracker.update(msg.status)
        if previous != msg.status:
            logger.info("status: %s -> %s", previous, msg.status)

        await self._batch.on_status(msg.status)

    async def handle_telemetry(self, payload: bytes) -> None:
        try:
            telemetry = Telemetry.model_validate_json(payload)
        except ValidationError as exc:
            logger.error("Invalid telemetry data: %s", exc)
            return

        await self._batch.on_telemetry(telemetry)
        await self._ws.send(TelemetryMessage(payload=telemetry))
