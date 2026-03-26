"""Payment configuration and Stripe integration settings."""

import os
from enum import Enum

from pydantic_settings import BaseSettings, SettingsConfigDict


class SubscriptionTier(str, Enum):
    """Subscription tier enumeration."""
    FREE = "free"
    PREMIUM = "premium"


class PaymentSettings(BaseSettings):
    """Payment and Stripe configuration settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Stripe Configuration
    stripe_api_key: str = os.getenv("STRIPE_API_KEY", "")
    stripe_webhook_secret: str = os.getenv("STRIPE_WEBHOOK_SECRET", "")
    
    # Stripe Price IDs (create these in Stripe Dashboard)
    stripe_price_free: str = os.getenv("STRIPE_PRICE_FREE", "price_free")
    stripe_price_premium_monthly: str = os.getenv("STRIPE_PRICE_PREMIUM_MONTHLY", "")
    stripe_price_premium_yearly: str = os.getenv("STRIPE_PRICE_PREMIUM_YEARLY", "")
    
    # Subscription Tiers Configuration
    free_tier_limits: dict = {
        "max_documents": 10,
        "max_file_size_mb": 10,
        "max_vectors": 1000,
        "rag_queries_per_day": 50,
    }
    
    premium_tier_limits: dict = {
        "max_documents": 1000,
        "max_file_size_mb": 50,
        "max_vectors": 100000,
        "rag_queries_per_day": -1,  # Unlimited
    }
    
    # Stripe Product Name
    stripe_product_name: str = "RAG Python Premium"


# Singleton instance
payment_settings = PaymentSettings()


def get_tier_limits(tier: str) -> dict:
    """Get limits for a specific subscription tier."""
    if tier == SubscriptionTier.PREMIUM.value:
        return payment_settings.premium_tier_limits
    return payment_settings.free_tier_limits
