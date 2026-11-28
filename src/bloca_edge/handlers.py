import json
import logging

from pydantic import ValidationError

from bloca_edge.models import Telemetry, TelemetryMessage
from bloca_edge.status import StatusTracker
from bloca_edge.store import Store
from bloca_edge.ws import WSClient

logger = logging.getLogger(__name__)


class Handlers:
    def __init__(
        self,
        store: Store,
        tracker: StatusTracker,
        ws: WSClient,
    ) -> None:
        self._store = store
        self._tracker = tracker
        self._ws = ws

    async def handle_status(self, payload: bytes) -> None:
        data = json.loads(payload)
        logger.info("status: %s", data)

    async def handle_telemetry(self, payload: bytes) -> None:
        try:
            telemetry = Telemetry.model_validate_json(payload)
        except ValidationError as exc:
            logger.error("Invalid telemetry data: %s", exc)
            return

        # if self._batch_id is not None:
        #     await self._store.add_reading(
        #         self._batch_id, telemetry.model_dump(mode="json")
        #     )
        # else:
        #     logger.debug(
        #         "Telemetry seq=%d with no open batch, not stored", telemetry.seq
        #     )

        await self._ws.send(TelemetryMessage(payload=telemetry))
