import random
from typing import List, Dict

class IntegrationService:
    @staticmethod
    async def get_shopify_sales(business_id: int) -> List[Dict]:
        """Mock Shopify sales data."""
        return [
            {"id": i, "total_price": random.uniform(50, 500), "currency": "USD", "created_at": "2026-03-23"}
            for i in range(10)
        ]

    @staticmethod
    async def get_stripe_balance(business_id: int) -> Dict:
        """Mock Stripe balance data."""
        return {
            "available": [{"amount": 54200, "currency": "usd"}],
            "pending": [{"amount": 1200, "currency": "usd"}]
        }

    @staticmethod
    async def get_ga4_metrics(business_id: int) -> Dict:
        """Mock Google Analytics 4 metrics."""
        return {
            "sessions": 1240,
            "bounce_rate": 0.35,
            "avg_session_duration": 180
        }
