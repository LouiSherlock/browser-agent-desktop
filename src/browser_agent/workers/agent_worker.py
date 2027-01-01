"""Background QThread running the async Browser Use agent."""

from __future__ import annotations

import asyncio
import logging
import time

from PySide6.QtCore import QThread, Signal

from browser_agent.config import get_config
from browser_agent.services.agent_service import AgentService


class _QtLogHandler(logging.Handler):
    """Forward ``browser_use`` log records to the UI log panel."""

    def __init__(self, callback) -> None:
        super().__init__(level=logging.INFO)
        self.callback = callback

    def emit(self, record: logging.LogRecord) -> None:
        try:
            if record.levelno < logging.INFO:
                return
            if "telemetry" in record.name:
                return
            message = record.getMessage()
            if not message.strip():
                return
            short_name = record.name.removeprefix("browser_use.")
            self.callback(f"[{short_name}] {message}")
        except Exception:
            self.handleError(record)


class AgentWorker(QThread):
    log = Signal(str)
    succeeded = Signal(int, str)
    failed = Signal(int, str)
    cancelled = Signal(int)
    finished_task = Signal(int, str, float)

    def __init__(self, task_id: int, task_text: str, parent=None) -> None:
        super().__init__(parent)
        self.task_id = task_id
        self.task_text = task_text
        self._loop: asyncio.AbstractEventLoop | None = None
        self._async_task: asyncio.Task | None = None
        self._stop_requested = False

    def run(self) -> None:  # executed in the worker thread
        started = time.monotonic()
        status = "failed"

        logger = logging.getLogger("browser_use")
        previous_level = logger.level
        handler = _QtLogHandler(self.log.emit)
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        try:
            self._async_task = loop.create_task(self._execute())
            result = loop.run_until_complete(self._async_task)
            status = "completed"
            self.succeeded.emit(self.task_id, result)
        except asyncio.CancelledError:
            status = "cancelled"
            self.cancelled.emit(self.task_id)
        except Exception as exc:  # noqa: BLE001 - surfaced in the UI
            status = "failed"
            self.failed.emit(self.task_id, f"{type(exc).__name__}: {exc}")
        finally:
            self._async_task = None
            self._loop = None
            try:
                pending = [t for t in asyncio.all_tasks(loop) if not t.done()]
                for task in pending:
                    task.cancel()
                if pending:
                    loop.run_until_complete(
                        asyncio.gather(*pending, return_exceptions=True)
                    )
            except Exception:
                pass
            try:
                loop.close()
            finally:
                asyncio.set_event_loop(None)
                logger.removeHandler(handler)
                logger.setLevel(previous_level)
            self.finished_task.emit(
                self.task_id, status, time.monotonic() - started
            )

    async def _execute(self) -> str:
        if self._stop_requested:
            raise asyncio.CancelledError
        service = AgentService(get_config())
        return await service.run(self.task_text, self.log.emit)

    def stop(self) -> None:
        """Request cancellation of the running ``agent.run()`` task."""
        self._stop_requested = True
        loop = self._loop
        task = self._async_task
        if loop is not None and task is not None and not loop.is_closed():
            try:
                loop.call_soon_threadsafe(task.cancel)
            except RuntimeError:
                pass
