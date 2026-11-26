from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from services.analytics_snapshot import get_detailed_report, list_detailed_reports
from services.auto_reports import (
    get_auto_reports_config,
    initialize_auto_reports_scheduler,
    list_auto_report_runs,
    trigger_auto_report_now,
    update_auto_reports_config,
)
from services.forecasting_analytics import run_forecasting_and_pricing_analysis
from services.retail_ml_pipeline import run_retail_forecasting_submission_pipeline
from services.supabase_reports import (
    get_saved_report,
    list_saved_reports,
    save_report,
    supabase_reports_enabled,
)

router = APIRouter()


class GenerateReportRequest(BaseModel):
    report_type: str
    date_range: dict = Field(default_factory=dict)
    include_full_tables: bool = True
    force_refresh: bool = False


class AutoReportConfigRequest(BaseModel):
    enabled: bool | None = None
    frequency: str | None = None
    time_utc: str | None = None
    weekday: int | None = None
    report_types: list[str] | None = None
    include_forecast_diagnostics: bool | None = None
    recipients: list[str] | None = None


@router.get("")
async def list_reports():
    try:
        live_reports = list_detailed_reports(force_refresh=False)
        saved = list_saved_reports()
        saved_ids = {item.get("id") for item in saved}
        reports = saved + [item for item in live_reports if item.get("id") not in saved_ids]
        return {
            "reports": reports,
            "count": len(reports),
            "status": "ready",
            "supabase_connected": supabase_reports_enabled(),
        }
    except FileNotFoundError as exc:
        return {
            "reports": [],
            "count": 0,
            "status": "missing_dataset",
            "error": str(exc),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to list reports: {exc}") from exc


@router.post("/generate")
async def generate_report(payload: GenerateReportRequest):
    normalized = payload.report_type.strip().lower()
    aliases = {
        "performance": "weekly-performance",
        "weekly-performance": "weekly-performance",
        "forecasting": "forecast-pricing",
        "pricing": "forecast-pricing",
        "forecast-pricing": "forecast-pricing",
        "operations": "product-revenue",
        "product-revenue": "product-revenue",
    }
    report_id = aliases.get(normalized, "weekly-performance")

    try:
        report = get_detailed_report(report_id=report_id, force_refresh=payload.force_refresh)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to generate report: {exc}") from exc
    generated_id = f"rpt-{int(datetime.now(timezone.utc).timestamp())}"
    stored_report = dict(report)
    stored_report["id"] = generated_id
    stored_report["generated_at"] = datetime.now(timezone.utc).isoformat()
    saved = save_report(
        generated_id,
        stored_report,
        include_full_tables=payload.include_full_tables,
    )

    return {
        "report_id": generated_id,
        "source_report_id": report_id,
        "status": "ready",
        "generated_at": stored_report["generated_at"],
        "report": stored_report,
        "include_full_tables": payload.include_full_tables,
        "supabase_saved": bool(saved),
        "supabase_connected": supabase_reports_enabled(),
    }


@router.get("/forecasting-pricing-analysis")
async def forecasting_pricing_analysis():
    """Run ARIMA + regression forecasting and pricing/ROI simulation."""
    return run_forecasting_and_pricing_analysis()


@router.get("/ml/submission-report")
async def ml_submission_report(force_refresh: bool = True):
    """Run ML-course submission pipeline on Tata online retail dataset."""
    return run_retail_forecasting_submission_pipeline(force_refresh=force_refresh)


@router.get("/auto-reports/config")
async def get_auto_reports_configuration():
    try:
        return get_auto_reports_config()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load auto-reports config: {exc}") from exc


@router.put("/auto-reports/config")
async def save_auto_reports_configuration(payload: AutoReportConfigRequest):
    try:
        updated = update_auto_reports_config(payload.model_dump(exclude_none=True))
        return {
            "status": "updated",
            "config": updated,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to save auto-reports config: {exc}") from exc


@router.post("/auto-reports/trigger")
async def trigger_auto_reports_run():
    try:
        run = trigger_auto_report_now()
        return {
            "status": "completed",
            "run": run,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Auto-report trigger failed: {exc}") from exc


@router.post("/auto-reports/reload-scheduler")
async def reload_auto_reports_scheduler():
    try:
        status = initialize_auto_reports_scheduler()
        return {
            "status": "reloaded",
            "scheduler": status,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to reload auto-reports scheduler: {exc}") from exc


@router.get("/auto-reports/runs")
async def list_auto_reports_runs(limit: int = Query(20, ge=1, le=100)):
    try:
        runs = list_auto_report_runs(limit=limit)
        return {
            "runs": runs,
            "count": len(runs),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load auto-report runs: {exc}") from exc


@router.get("/{report_id}")
async def get_report(report_id: str, force_refresh: bool = Query(False)):
    saved = get_saved_report(report_id)
    if saved:
        return saved
    try:
        report = get_detailed_report(report_id=report_id, force_refresh=force_refresh)
        return report
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to build report: {exc}") from exc
