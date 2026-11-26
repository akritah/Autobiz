import os
from fastapi import APIRouter, HTTPException

router = APIRouter()

VALID_SERVICES = {"shopify", "stripe", "google_analytics"}
_connected_services: set[str] = set()


def _configured(service: str) -> bool:
    key_map = {
        "shopify": "SHOPIFY_ACCESS_TOKEN",
        "stripe": "STRIPE_API_KEY",
        "google_analytics": "GOOGLE_ANALYTICS_ID",
    }
    return bool(os.getenv(key_map[service], "").strip()) or service in _connected_services


def _status(service: str) -> dict:
    connected = _configured(service)
    return {
        "service": service,
        "connected": connected,
        "last_sync": None,
        "health": "ok" if connected else "not_configured",
    }


def _validate_service(service: str):
    if service not in VALID_SERVICES:
        raise HTTPException(status_code=400, detail="Unsupported service")


@router.get("")
async def list_integrations():
    return {"integrations": [_status(service) for service in sorted(VALID_SERVICES)]}


@router.get("/{service}/status")
async def get_integration_status(service: str):
    _validate_service(service)
    return _status(service)


@router.post("/{service}/connect")
async def connect_integration(service: str):
    _validate_service(service)
    if not _configured(service):
        raise HTTPException(
            status_code=501,
            detail=f"{service} integration requires its backend environment variable",
        )
    _connected_services.add(service)
    return {"success": True, "message": f"{service} integration is configured"}


@router.delete("/{service}/disconnect")
async def disconnect_integration(service: str):
    _validate_service(service)
    _connected_services.discard(service)
    return {"success": True, "service": service, "connected": False}
