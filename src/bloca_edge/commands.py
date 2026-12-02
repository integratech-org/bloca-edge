import logging
from typing import Annotated

from pydantic import Field, TypeAdapter, ValidationError

from bloca_edge.models import (
    CommandAck,
    CommandAckMessage,
    MachineStatus,
    StartCommand,
    StopCommand,
)
from bloca_edge.mqtt import TOPIC_CMD, MQTTClient
from bloca_edge.status import StatusTracker
from bloca_edge.ws import WSClient

Command = TypeAdapter(
    Annotated[StartCommand | StopCommand, Field(discriminator="type")]
)

logger = logging.getLogger(__name__)

MAX_REMEMBERED = 100


class Commands:
    def __init__(self, ws: WSClient, mqtt: MQTTClient, tracker: StatusTracker) -> None:
        self._ws = ws
        self._mqtt = mqtt
        self._tracker = tracker
        self._acks: dict[str, CommandAck] = {}

    async def handle(self, raw: str | bytes) -> None:
        try:
            cmd = Command.validate_json(raw)
        except ValidationError as exc:
            logger.error("Invalid command data: %s", exc)
            return

        previous = self._acks.get(cmd.command_id)
        if previous is not None:
            logger.info("Duplicate command %s, re-sending ack", cmd.command_id)
            await self._ws.send(CommandAckMessage(payload=previous))
            return

        if isinstance(cmd, StartCommand) and self._tracker.status not in (
            MachineStatus.idle,
            MachineStatus.done,
        ):
            await self._ack(
                cmd.command_id,
                False,
                f"cannot start machine in state {self._tracker.status}",
            )
            return

        if isinstance(cmd, StopCommand) and self._tracker.status not in (
            MachineStatus.running,
            MachineStatus.unknown,
        ):
            await self._ack(
                cmd.command_id,
                False,
                f"cannot stop machine in state {self._tracker.status}",
            )
            return

        try:
            await self._mqtt.publish(
                topic=TOPIC_CMD, payload=cmd.model_dump_json(exclude={"command_id"})
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to publish command: %s", exc)
            await self._ack(cmd.command_id, False, f"could not reach machine: {exc}")
            return

        await self._ack(cmd.command_id, True, None)

    async def _ack(self, command_id: str, success: bool, message: str | None) -> None:
        ack = CommandAck(command_id=command_id, success=success, message=message)
        if success:
            self._acks[command_id] = ack
            if len(self._acks) > MAX_REMEMBERED:
                self._acks.pop(next(iter(self._acks)))
        await self._ws.send(CommandAckMessage(payload=ack))
