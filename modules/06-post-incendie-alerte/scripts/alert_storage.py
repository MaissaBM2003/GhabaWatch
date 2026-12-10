"""Maintain an idempotent local alert history and atomic send claims."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3


class History:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS alerts (
                alert_id TEXT PRIMARY KEY, mode TEXT NOT NULL, state TEXT NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0, updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                error TEXT
            )""")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        try:
            with db:
                yield db
        finally:
            db.close()

    def register(self, alert_id: str, mode: str) -> None:
        with self.connect() as db:
            db.execute("INSERT OR IGNORE INTO alerts(alert_id,mode,state) VALUES (?,?,'detected')",
                       (alert_id, mode))

    def simulate(self, alert_id: str) -> bool:
        with self.connect() as db:
            return db.execute("""UPDATE alerts SET state='simulated', updated_at=CURRENT_TIMESTAMP
                              WHERE alert_id=? AND state='detected'""", (alert_id,)).rowcount == 1

    def claim(self, alert_id: str, attempts: int = 3) -> bool:
        with self.connect() as db:
            return db.execute("""UPDATE alerts SET state='pending', attempts=attempts+1, mode='LIVE_SEND',
                              updated_at=CURRENT_TIMESTAMP, error=NULL
                              WHERE alert_id=? AND state IN ('detected','simulated','failed')
                              AND attempts < ?""", (alert_id, attempts)).rowcount == 1

    def finish(self, alert_id: str, state: str, error: str | None = None) -> None:
        if state not in {"sent", "failed", "pending", "rejected"}:
            raise ValueError("État SMTP invalide")
        with self.connect() as db:
            db.execute("""UPDATE alerts SET state=?, updated_at=CURRENT_TIMESTAMP, error=?
                       WHERE alert_id=? AND state='pending'""", (state, error, alert_id))

    def state(self, alert_id: str) -> str:
        with self.connect() as db:
            return db.execute("SELECT state FROM alerts WHERE alert_id=?", (alert_id,)).fetchone()[0]
