import logging
import uuid

from bloca_edge.models import MachineStatus, Telemetry
from bloca_edge.store import Store

logger = logging.getLogger(__name__)


class BatchManager:
    def __init__(self, store: Store) -> None:
        self._store = store
        self._batch_id: str | None = None

    @property
    def batch_id(self) -> str | None:
        return self._batch_id

    async def resume(self) -> None:
        self._batch_id = await self._store.get_running_batch()
        if self._batch_id:
            logger.info("Resuming batch %s", self._batch_id)

    async def on_status(self, status: MachineStatus) -> None:
        if status == MachineStatus.running and self._batch_id is None:
            self._batch_id = uuid.uuid4().hex
            await self._store.start_batch(self._batch_id)
            logger.info("Started new batch %s", self._batch_id)

        elif status == MachineStatus.done and self._batch_id:
            await self._finish("ended")

        elif status in (MachineStatus.idle, MachineStatus.fault) and self._batch_id:
            await self._finish("aborted")

    async def on_telemetry(self, t: Telemetry) -> bool:
        if self._batch_id is None:
            logger.debug("Telemetry seq=%d with no open batch, skipped", t.seq)
            return False
        await self._store.add_reading(self._batch_id, t.model_dump(mode="json"))
        return True

    async def _finish(self, status: str) -> None:
        batch_id, self._batch_id = self._batch_id, None
        if batch_id is None:
            return
        await self._store.end_batch(batch_id, status)
        logger.info("Batch %s %s", batch_id, status)
