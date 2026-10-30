import sqlite3
import threading
from datetime import datetime, timezone

class EventStore:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL, type TEXT NOT NULL,
                target_id INTEGER, message TEXT NOT NULL
            )
        """)
        self.connection.commit()

    def append(self, kind, target_id, message):
        timestamp = datetime.now(timezone.utc).isoformat()
        with self.lock, self.connection:
            cursor = self.connection.execute(
                "INSERT INTO events(timestamp,type,target_id,message) VALUES(?,?,?,?)",
                (timestamp, kind, target_id, message))
            return dict(id=cursor.lastrowid, timestamp=timestamp, type=kind,
                        target_id=target_id, message=message)

    def list(self, limit=100, before=None):
        with self.lock:
            rows = self.connection.execute(
                "SELECT id,timestamp,type,target_id,message FROM events WHERE id < ? ORDER BY id DESC LIMIT ?",
                (before if before is not None else 9223372036854775807, limit)).fetchall()
        return [dict(zip(("id", "timestamp", "type", "target_id", "message"), row)) for row in rows]

    def close(self):
        self.connection.close()

