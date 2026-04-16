from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException

router = APIRouter()

VALID_SERVICES = {"shopify", "stripe", "google_analytics"}


def _validate_service(service: str):
    if service not in VALID_SERVICES:
        raise HTTPException(status_code=400, detail="Unsupported service")


@router.get("")
async def list_integrations():
    return {
        "integrations": [
            {
                "service": "shopify",
                "connected": True,
                "last_sync": "2026-03-25T08:35:00Z",
                "health": "ok",
            },
            {
                "service": "stripe",
                "connected": True,
                "last_sync": "2026-03-25T08:32:00Z",
                "health": "ok",
            },
            {
                "service": "google_analytics",
                "connected": False,
                "last_sync": "N/A",
                "health": "error",
            },
        ]
    }


@router.get("/{service}/status")
async def get_integration_status(service: str):
    _validate_service(service)
    connected = service != "google_analytics"
    return {
        "service": service,
        "connected": connected,
        "last_sync": datetime.now(timezone.utc).isoformat() if connected else "N/A",
        "health": "ok" if connected else "error",
    }


@router.post("/{service}/connect")
async def connect_integration(service: str):
    _validate_service(service)
    return {"success": True, "message": f"{service} connected successfully"}


@router.delete("/{service}/disconnect")
async def disconnect_integration(service: str):
    _validate_service(service)
    return {"success": True}
