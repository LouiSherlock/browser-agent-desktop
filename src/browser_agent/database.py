"""SQLite persistence for task history."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from browser_agent.config import ROOT_DIR

DB_PATH = ROOT_DIR / "data" / "app.db"


@dataclass
class TaskRow:
    id: int
    task: str
    status: str
    result: str
    created_at: str
    finished_at: str
    duration_seconds: float | None


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or DB_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT NOT NULL,
                status TEXT NOT NULL,
                result TEXT,
                created_at TEXT NOT NULL,
                finished_at TEXT,
                duration_seconds REAL
            )
            """
        )
        self.conn.commit()
        # Tasks that were running when the app was closed can never finish.
        self.conn.execute(
            "UPDATE tasks SET status='interrupted' WHERE status='running'"
        )
        self.conn.commit()

    def add_task(self, task: str, status: str = "running") -> int:
        cur = self.conn.execute(
            "INSERT INTO tasks(task, status, result, created_at) VALUES (?, ?, '', ?)",
            (task, status, _utc_now()),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def finish_task(
        self,
        task_id: int,
        status: str,
        result: str = "",
        duration_seconds: float | None = None,
    ) -> None:
        self.conn.execute(
            """
            UPDATE tasks
               SET status = ?, result = ?, finished_at = ?, duration_seconds = ?
             WHERE id = ?
            """,
            (status, result, _utc_now(), duration_seconds, task_id),
        )
        self.conn.commit()

    def recent_tasks(self, limit: int = 100) -> list[TaskRow]:
        rows = self.conn.execute(
            """
            SELECT id, task, status, result, created_at, finished_at, duration_seconds
              FROM tasks
             ORDER BY id DESC
             LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [self._to_row(row) for row in rows]

    def delete_task(self, task_id: int) -> None:
        self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()

    def clear_history(self) -> None:
        self.conn.execute("DELETE FROM tasks WHERE status != 'running'")
        self.conn.commit()

    @staticmethod
    def _to_row(row: sqlite3.Row) -> TaskRow:
        return TaskRow(
            id=row["id"],
            task=row["task"],
            status=row["status"],
            result=row["result"] or "",
            created_at=row["created_at"] or "",
            finished_at=row["finished_at"] or "",
            duration_seconds=row["duration_seconds"],
        )

    def close(self) -> None:
        self.conn.close()
