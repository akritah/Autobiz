from fastapi import APIRouter, Depends
from ..services.integration_service import IntegrationService
from .auth import login_for_access_token # Just to show dependency

router = APIRouter()

@router.get("/summary")
async def get_dashboard_summary():
    shopify_data = await IntegrationService.get_shopify_sales(1)
    stripe_data = await IntegrationService.get_stripe_balance(1)
    ga4_data = await IntegrationService.get_ga4_metrics(1)
    
    total_revenue = sum(item["total_price"] for item in shopify_data)
    
    return {
        "kpis": [
            {"name": "Revenue", "value": f"${total_revenue:,.2f}", "change": "+12.5%"},
            {"name": "Users", "value": f"{ga4_data['sessions']:,}", "change": "+5.2%"},
            {"name": "Stripe Balance", "value": f"${stripe_data['available'][0]['amount']/100:,.2f}", "change": "Stable"},
        ],
        "alerts": [
            {"id": 1, "text": "Marketing Agent suggests increasing budget by 10%", "type": "suggestion"}
        ]
    }
