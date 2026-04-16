import random
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .models import Base, User, Business, Transaction, Integration
from ..core.config import settings
from ..core.security import get_password_hash

def seed_db():
    engine = create_engine(settings.DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()

    # 1. Create User
    user = User(
        email="admin@example.com",
        hashed_password=get_password_hash("password"),
        full_name="Startup Founder",
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # 2. Create Business
    business = Business(
        name="AutoBiz Solutions",
        owner_id=user.id,
        industry="SaaS"
    )
    db.add(business)
    db.commit()
    db.refresh(business)

    # 3. Create Transactions (Mock data for the last 30 days)
    for i in range(50):
        transaction = Transaction(
            business_id=business.id,
            amount=random.uniform(10, 500),
            currency="USD",
            status="completed",
            description=f"Subscription Payment {i}",
            created_at=datetime.utcnow() - timedelta(days=random.randint(0, 30))
        )
        db.add(transaction)

    # 4. Create Integrations
    integrations = [
        Integration(business_id=business.id, provider="shopify", is_active=True, credentials={"api_key": "mock"}),
        Integration(business_id=business.id, provider="stripe", is_active=True, credentials={"api_key": "mock"}),
    ]
    db.add_all(integrations)
    
    db.commit()
    print("Database seeded successfully with users, business, transactions, and integrations.")

if __name__ == "__main__":
    seed_db()
