"""Pydantic schemas for payment endpoints."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class SubscriptionResponse(BaseModel):
    """Response with subscription details."""
    
    tier: str = Field(..., description="Subscription tier (free/premium)")
    status: str = Field(..., description="Subscription status")
    current_period_end: Optional[datetime] = Field(None, description="Current period end date")


class CheckoutRequest(BaseModel):
    """Request to create checkout session."""
    
    price_id: str = Field(..., description="Stripe price ID")
    success_url: str = Field(..., description="URL after successful payment")
    cancel_url: str = Field(..., description="URL after cancelled payment")


class CheckoutResponse(BaseModel):
    """Response with checkout session URL."""
    
    checkout_url: str = Field(..., description="Stripe checkout session URL")


class PortalResponse(BaseModel):
    """Response with customer portal URL."""
    
    portal_url: str = Field(..., description="Stripe customer portal URL")


class WebhookResponse(BaseModel):
    """Response from webhook processing."""
    
    event: str = Field(..., description="Event type processed")
    processed: bool = Field(..., description="Whether event was processed successfully")


class TierLimitsResponse(BaseModel):
    """Response with tier limits."""
    
    tier: str
    limits: dict


class UsageStatsResponse(BaseModel):
    """Response with current usage statistics."""
    
    documents_count: int
    vectors_count: int
    queries_today: int
    limits: dict
