import asyncio
import logging

from bloca_edge.batch import BatchManager
from bloca_edge.config import get_settings
from bloca_edge.handlers import Handlers
from bloca_edge.heartbeat import HeartbeatSender
from bloca_edge.mqtt import TOPIC_STATUS, TOPIC_TELEMETRY, MQTTClient
from bloca_edge.status import StatusTracker
from bloca_edge.store import Store
from bloca_edge.ws import WSClient

logger = logging.getLogger(__name__)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
    )
    settings = get_settings()

    logger.info("bloca-edge server starting")

    store = Store(path=settings.db_path)
    await store.open()

    try:
        batch = BatchManager(store=store)
        await batch.resume()

        tracker = StatusTracker(stale_after_s=settings.status_stale_after_s)

        ws = WSClient(
            settings=settings,
        )

        handlers = Handlers(
            store=store,
            tracker=tracker,
            batch=batch,
            ws=ws,
        )

        mqtt = MQTTClient(
            settings=settings,
            handlers={
                TOPIC_STATUS: handlers.handle_status,
                TOPIC_TELEMETRY: handlers.handle_telemetry,
            },
        )

        heartbeat = HeartbeatSender(
            ws=ws,
            tracker=tracker,
            interval_s=settings.heartbeat_interval_s,
        )

        async with asyncio.TaskGroup() as tg:
            tg.create_task(ws.run())
            tg.create_task(mqtt.run())
            tg.create_task(heartbeat.run())

    finally:
        await store.close()
        logger.info("bloca-edge server stopped")


if __name__ == "__main__":
    asyncio.run(main())
