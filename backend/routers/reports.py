from datetime import datetime, timezone
from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter()


class GenerateReportRequest(BaseModel):
    report_type: str
    date_range: dict = Field(default_factory=dict)


@router.get("")
async def list_reports():
    return {
        "reports": [
            {
                "id": "rpt-001",
                "title": "Inventory Risk Snapshot",
                "type": "inventory",
                "created_at": "2026-03-24T09:00:00Z",
                "status": "ready",
            },
            {
                "id": "rpt-002",
                "title": "Dynamic Pricing Performance",
                "type": "pricing",
                "created_at": "2026-03-24T12:30:00Z",
                "status": "ready",
            },
            {
                "id": "rpt-003",
                "title": "Sales Forecast vs Actuals",
                "type": "sales_ops",
                "created_at": "2026-03-25T07:50:00Z",
                "status": "queued",
            },
        ]
    }


@router.get("/{report_id}")
async def get_report(report_id: str):
    return {
        "id": report_id,
        "title": "Report Detail",
        "status": "ready",
        "generated_at": "2026-03-25T08:00:00Z",
    }


@router.post("/generate")
async def generate_report(payload: GenerateReportRequest):
    report_id = f"rpt-{int(datetime.now(timezone.utc).timestamp())}"
    return {"report_id": report_id, "status": "generating"}
