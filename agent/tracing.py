
import json
import time

from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.config import TRACE_DIR


def utc_timestamp() -> str:
    """Return the current UTC timestamp."""

    return datetime.now(timezone.utc).isoformat()


class RunTracer:
    """Collect and persist structured agent execution traces."""

    def __init__(
        self,
        run_id: str,
        user_query: str,
    ):

        self.run_id = run_id
        self.user_query = user_query

        self.started_at = utc_timestamp()
        self.start_time = time.perf_counter()

        self.events: list[dict[str, Any]] = []

        self.token_usage: dict[str, Any] = {}

        self.trace_directory = Path(TRACE_DIR)

        self.trace_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

    def record(
        self,
        event: str,
        **details: Any,
    ) -> None:
        """Record a structured trace event."""

        trace_event = {
            **details,
            "sequence": len(self.events) + 1,
            "timestamp": utc_timestamp(),
            "event": event,
        }

        self.events.append(trace_event)

    def set_token_usage(
        self,
        token_usage: dict[str, Any],
    ) -> None:
        """Store LLM token consumption."""

        self.token_usage = token_usage

    def save(
        self,
        status: str,
        final_report: dict | None = None,
        error: str | None = None,
    ) -> Path:
        """Persist the complete execution trace."""

        duration = round(
            time.perf_counter() - self.start_time,
            3,
        )

        trace_data = {
            "run_id": self.run_id,

            "user_query": self.user_query,

            "started_at": self.started_at,

            "finished_at": utc_timestamp(),

            "duration_seconds": duration,

            "status": status,

            "total_events": len(self.events),

            "token_usage": self.token_usage,

            "events": self.events,

            "final_report": final_report,

            "error": error,
        }

        file_path = (
            self.trace_directory
            / f"run_{self.run_id}.json"
        )

        temporary_path = file_path.with_suffix(
            ".json.tmp"
        )

        with temporary_path.open(
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                trace_data,
                file,
                indent=2,
                ensure_ascii=False,
            )

        temporary_path.replace(file_path)

        print(
            f"\n[Trace] Execution trace saved: "
            f"{file_path}"
        )

        return file_path


_active_tracer: ContextVar[RunTracer | None] = (
    ContextVar(
        "active_tracer",
        default=None,
    )
)


def set_tracer(tracer: RunTracer):
    """Associate a tracer with the current execution context."""

    return _active_tracer.set(tracer)


def get_tracer() -> RunTracer | None:
    """Retrieve the active run tracer."""

    return _active_tracer.get()


def reset_tracer(token) -> None:
    """Restore the previous tracing context."""

    _active_tracer.reset(token)


def trace_event(
    event: str,
    **details: Any,
) -> None:
    """Record an event when tracing is enabled."""

    tracer = get_tracer()

    if tracer is not None:

        tracer.record(
            event,
            **details,
        )
