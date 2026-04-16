from fastapi import APIRouter, Depends
from ..services.integration_service import IntegrationService

router = APIRouter()

@router.get("/")
async def list_integrations():
    return [
        {"id": "shopify", "name": "Shopify", "status": "connected", "last_sync": "5 minutes ago"},
        {"id": "stripe", "name": "Stripe", "status": "connected", "last_sync": "12 minutes ago"},
        {"id": "ga4", "name": "Google Analytics 4", "status": "disconnected", "last_sync": "N/A"},
        {"id": "sendgrid", "name": "SendGrid", "status": "connected", "last_sync": "1 hour ago"},
    ]

@router.post("/{provider}/connect")
async def connect_integration(provider: str):
    return {"message": f"Successfully connected to {provider.capitalize()}"}

@router.post("/{provider}/disconnect")
async def disconnect_integration(provider: str):
    return {"message": f"Disconnected from {provider.capitalize()}"}
