import time
from pathlib import Path

import aiosqlite

SCHEMA = (Path(__file__).parent.parent.parent / "sql" / "schema.sql").read_text()


class Store:
    def __init__(self, path: Path) -> None:
        self._path = Path(path)
        self._db: aiosqlite.Connection | None = None

    @property
    def db(self) -> aiosqlite.Connection:
        if self._db is None:
            raise RuntimeError("Database is not open")
        return self._db

    async def open(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(self._path)
        self._db.row_factory = aiosqlite.Row
        await self._db.execute("PRAGMA journal_mode=WAL")
        await self._db.execute("PRAGMA synchronous=NORMAL")
        await self._db.execute("PRAGMA foreign_keys=ON")
        await self._db.executescript(SCHEMA)
        await self._db.commit()

    async def close(self) -> None:
        if self._db:
            await self._db.close()
            self._db = None

    async def start_batch(self, batch_id: str, ldpe_pct: float | None = None) -> None:
        await self.db.execute(
            "INSERT OR IGNORE into batches (id, started_at, ldpe_pct) VALUES (?, ?, ?);",
            (batch_id, time.time(), ldpe_pct),
        )
        await self.db.commit()

    async def end_batch(self, batch_id: str, status: str = "ended") -> None:
        await self.db.execute(
            "UPDATE batches SET status = ?, ended_at = ? WHERE id = ?",
            (status, time.time(), batch_id),
        )
        await self.db.commit()

    async def get_running_batch(self) -> str | None:
        async with self.db.execute(
            "SELECT id FROM batches WHERE status = 'running' LIMIT 1"
        ) as cur:
            row = await cur.fetchone()
            return row["id"] if row else None

    async def add_reading(self, batch_id: str, r: dict) -> None:
        await self.db.execute(
            """
            INSERT OR IGNORE into readings
            (batch_id, seq, ts, phase, phase_elapsed_s, temp_c, power_kw, pressure_mpa, height_cm)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                batch_id,
                r["seq"],
                time.time(),
                r["phase"],
                r["phase_elapsed_s"],
                r["temp_c"],
                r["power_kw"],
                r["pressure_mpa"],
                r["height_cm"],
            ),
        )
        await self.db.commit()

    async def get_readings(self, batch_id: str) -> list[dict]:
        async with self.db.execute(
            "SELECT * FROM readings WHERE batch_id = ? ORDER BY seq",
            (batch_id,),
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]
