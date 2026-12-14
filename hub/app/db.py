"""Cache de estado dos dispositivos em SQLite.

Não é a fonte da verdade (isso são os próprios dispositivos/integrações);
serve para responder rápido a GET /devices sem consultar tudo ao vivo,
e para manter o último estado conhecido caso um dispositivo fique offline.
"""

import json
import sqlite3
from pathlib import Path

from .models import Device


class DeviceStore:
    def __init__(self, db_path: str = "hub.db"):
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS devices (
                    id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL
                )
                """
            )

    def upsert(self, device: Device) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO devices (id, payload) VALUES (?, ?) "
                "ON CONFLICT(id) DO UPDATE SET payload = excluded.payload",
                (device.id, device.model_dump_json()),
            )

    def get(self, device_id: str) -> Device | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM devices WHERE id = ?", (device_id,)
            ).fetchone()
        if row is None:
            return None
        return Device.model_validate_json(row[0])

    def all(self) -> list[Device]:
        with self._connect() as conn:
            rows = conn.execute("SELECT payload FROM devices").fetchall()
        return [Device.model_validate_json(r[0]) for r in rows]
