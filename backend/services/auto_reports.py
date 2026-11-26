from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import threading
from typing import Any

from services.analytics_snapshot import get_detailed_report
from services.forecasting_analytics import run_forecasting_and_pricing_analysis

try:
    from apscheduler.schedulers.background import BackgroundScheduler
except Exception:  # pragma: no cover
    BackgroundScheduler = None


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
CONFIG_FILE = DATA_DIR / "auto_reports_config.json"
RUNS_FILE = DATA_DIR / "auto_reports_runs.json"
JOB_ID = "autobiz-auto-reports"
MAX_RUN_HISTORY = 100

VALID_REPORT_TYPES = {"weekly-performance", "forecast-pricing", "product-revenue"}
VALID_FREQUENCIES = {"daily", "weekly"}

DEFAULT_CONFIG: dict[str, Any] = {
    "enabled": False,
    "frequency": "weekly",
    "time_utc": "09:00",
    "weekday": 1,
    "report_types": ["weekly-performance", "forecast-pricing"],
    "include_forecast_diagnostics": True,
    "recipients": ["demo@example.com"],
}

_lock = threading.Lock()
_scheduler = None
_scheduler_error: str | None = None


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_data_dir() -> None:
    DATA_DIR.mkdir(exist_ok=True)


def _load_json(path: Path, fallback: Any) -> Any:
    try:
        if path.exists():
            with path.open("r", encoding="utf-8") as handle:
                return json.load(handle)
    except Exception as exc:
        print(f"[auto-reports] Could not read {path.name}: {exc}")
    return deepcopy(fallback)


def _save_json(path: Path, payload: Any) -> None:
    try:
        _ensure_data_dir()
        with path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
    except Exception as exc:
        print(f"[auto-reports] Could not save {path.name}: {exc}")


def _load_config() -> dict[str, Any]:
    loaded = _load_json(CONFIG_FILE, DEFAULT_CONFIG)
    if not isinstance(loaded, dict):
        loaded = deepcopy(DEFAULT_CONFIG)

    merged = deepcopy(DEFAULT_CONFIG)
    merged.update(loaded)
    return _validate_and_normalize(merged)


def _save_config(config: dict[str, Any]) -> None:
    _save_json(CONFIG_FILE, config)


def _load_runs() -> list[dict[str, Any]]:
    loaded = _load_json(RUNS_FILE, [])
    if isinstance(loaded, list):
        return loaded
    return []


def _save_runs(runs: list[dict[str, Any]]) -> None:
    _save_json(RUNS_FILE, runs[:MAX_RUN_HISTORY])


def _validate_time(value: str) -> str:
    if not isinstance(value, str) or ":" not in value:
        raise ValueError("time_utc must be in HH:MM format")
    hour_part, minute_part = value.split(":", 1)
    if not hour_part.isdigit() or not minute_part.isdigit():
        raise ValueError("time_utc must contain numeric HH:MM values")
    hour = int(hour_part)
    minute = int(minute_part)
    if hour < 0 or hour > 23:
        raise ValueError("time_utc hour must be between 0 and 23")
    if minute < 0 or minute > 59:
        raise ValueError("time_utc minute must be between 0 and 59")
    return f"{hour:02d}:{minute:02d}"


def _validate_and_normalize(config: dict[str, Any]) -> dict[str, Any]:
    normalized = deepcopy(DEFAULT_CONFIG)
    normalized.update(config)

    normalized["enabled"] = bool(normalized.get("enabled", False))

    frequency = str(normalized.get("frequency", "weekly")).strip().lower()
    if frequency not in VALID_FREQUENCIES:
        raise ValueError("frequency must be one of: daily, weekly")
    normalized["frequency"] = frequency

    normalized["time_utc"] = _validate_time(str(normalized.get("time_utc", "09:00")))

    weekday = normalized.get("weekday", 1)
    try:
        weekday = int(weekday)
    except Exception as exc:
        raise ValueError("weekday must be an integer 0-6 (Mon=0)") from exc
    if weekday < 0 or weekday > 6:
        raise ValueError("weekday must be between 0 and 6 (Mon=0)")
    normalized["weekday"] = weekday

    report_types_raw = normalized.get("report_types", [])
    if not isinstance(report_types_raw, list):
        raise ValueError("report_types must be a list")
    report_types = []
    for report_id in report_types_raw:
        key = str(report_id).strip().lower()
        if key in VALID_REPORT_TYPES and key not in report_types:
            report_types.append(key)
    if not report_types:
        report_types = ["weekly-performance"]
    normalized["report_types"] = report_types

    normalized["include_forecast_diagnostics"] = bool(
        normalized.get("include_forecast_diagnostics", True)
    )

    recipients_raw = normalized.get("recipients", [])
    if not isinstance(recipients_raw, list):
        raise ValueError("recipients must be a list")
    recipients: list[str] = []
    for recipient in recipients_raw:
        email = str(recipient).strip()
        if email and email not in recipients:
            recipients.append(email)
    normalized["recipients"] = recipients

    return normalized


def _append_run(run_record: dict[str, Any]) -> None:
    with _lock:
        runs = _load_runs()
        runs.insert(0, run_record)
        _save_runs(runs)


def _build_forecast_diagnostics_snapshot() -> dict[str, Any]:
    diagnostics = run_forecasting_and_pricing_analysis()
    highlights: list[str] = []
    report = diagnostics.get("report") if isinstance(diagnostics, dict) else None
    if isinstance(report, dict):
        highlights = [str(item) for item in report.get("highlights", [])][:6]

    summary = {
        "status": str(diagnostics.get("status", "unknown")) if isinstance(diagnostics, dict) else "unknown",
        "generated_at": _now_iso(),
        "highlights": highlights,
    }
    return summary


def _run_auto_report_pipeline(trigger: str) -> dict[str, Any]:
    started_at = _now_iso()
    config = _load_config()
    run_id = f"auto-{int(datetime.now(timezone.utc).timestamp())}"

    try:
        report_outputs: list[dict[str, Any]] = []
        for report_id in config["report_types"]:
            report = get_detailed_report(report_id=report_id, force_refresh=True)
            report_outputs.append(
                {
                    "id": report.get("id", report_id),
                    "title": report.get("title", report_id),
                    "type": report.get("type", "dataset_report"),
                    "generated_at": report.get("generated_at", _now_iso()),
                    "executive_summary": str(report.get("executive_summary", ""))[:700],
                    "recommendations": report.get("recommendations", [])[:5],
                }
            )

        forecast_diagnostics = None
        if config.get("include_forecast_diagnostics", False):
            try:
                forecast_diagnostics = _build_forecast_diagnostics_snapshot()
            except Exception as exc:
                forecast_diagnostics = {
                    "status": "failed",
                    "generated_at": _now_iso(),
                    "error": str(exc),
                    "highlights": [],
                }

        run_record = {
            "run_id": run_id,
            "trigger": trigger,
            "status": "completed",
            "started_at": started_at,
            "completed_at": _now_iso(),
            "frequency": config["frequency"],
            "time_utc": config["time_utc"],
            "weekday": config["weekday"],
            "recipients": config["recipients"],
            "report_count": len(report_outputs),
            "reports": report_outputs,
            "forecast_diagnostics": forecast_diagnostics,
            "delivery_status": "simulated",
            "delivery_message": "Reports generated and ready for delivery.",
        }
        _append_run(run_record)
        return run_record
    except Exception as exc:
        run_record = {
            "run_id": run_id,
            "trigger": trigger,
            "status": "failed",
            "started_at": started_at,
            "completed_at": _now_iso(),
            "error": str(exc),
        }
        _append_run(run_record)
        raise


def _schedule_job(config: dict[str, Any]) -> None:
    global _scheduler_error

    if _scheduler is None:
        return

    existing = _scheduler.get_job(JOB_ID)
    if existing is not None:
        _scheduler.remove_job(JOB_ID)

    if not config.get("enabled"):
        return

    hour, minute = config["time_utc"].split(":")
    hour = int(hour)
    minute = int(minute)

    trigger_kwargs: dict[str, Any] = {
        "hour": hour,
        "minute": minute,
        "id": JOB_ID,
        "replace_existing": True,
    }
    if config["frequency"] == "weekly":
        trigger_kwargs["day_of_week"] = str(config["weekday"])

    try:
        _scheduler.add_job(
            lambda: _run_auto_report_pipeline("scheduled"),
            "cron",
            **trigger_kwargs,
        )
        _scheduler_error = None
    except Exception as exc:
        _scheduler_error = str(exc)
        raise


def initialize_auto_reports_scheduler() -> dict[str, Any]:
    global _scheduler, _scheduler_error

    with _lock:
        _ensure_data_dir()
        config = _load_config()

        if BackgroundScheduler is None:
            _scheduler = None
            _scheduler_error = "apscheduler is not installed"
            return get_auto_reports_status()

        if _scheduler is None:
            _scheduler = BackgroundScheduler(timezone="UTC")
            _scheduler.start()

        try:
            _schedule_job(config)
            _scheduler_error = None
        except Exception as exc:
            _scheduler_error = str(exc)

        return get_auto_reports_status()


def shutdown_auto_reports_scheduler() -> None:
    global _scheduler
    with _lock:
        if _scheduler is not None:
            try:
                _scheduler.shutdown(wait=False)
            except Exception as exc:
                print(f"[auto-reports] Scheduler shutdown warning: {exc}")
            _scheduler = None


def get_auto_reports_status() -> dict[str, Any]:
    config = _load_config()
    job = _scheduler.get_job(JOB_ID) if _scheduler is not None else None

    return {
        "scheduler_ready": _scheduler is not None,
        "scheduler_error": _scheduler_error,
        "enabled": config.get("enabled", False),
        "next_run_utc": job.next_run_time.isoformat() if job and job.next_run_time else None,
    }


def get_auto_reports_config() -> dict[str, Any]:
    config = _load_config()
    return {
        **config,
        **get_auto_reports_status(),
        "supported_report_types": sorted(VALID_REPORT_TYPES),
        "supported_frequencies": sorted(VALID_FREQUENCIES),
    }


def update_auto_reports_config(changes: dict[str, Any]) -> dict[str, Any]:
    with _lock:
        current = _load_config()
        updated = deepcopy(current)
        updated.update(changes)
        normalized = _validate_and_normalize(updated)
        _save_config(normalized)

        if _scheduler is not None:
            _schedule_job(normalized)

    return get_auto_reports_config()


def trigger_auto_report_now() -> dict[str, Any]:
    return _run_auto_report_pipeline(trigger="manual")


def list_auto_report_runs(limit: int = 20) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 100))
    runs = _load_runs()
    return runs[:safe_limit]
