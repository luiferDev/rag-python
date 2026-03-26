"""Payment router for subscription management."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user, get_db_session
from app.db.models import Document, Subscription, SubscriptionStatus, SubscriptionTier, User
from app.payments.config import get_tier_limits, payment_settings
from app.payments.schemas import (
    CheckoutRequest,
    CheckoutResponse,
    PortalResponse,
    SubscriptionResponse,
    TierLimitsResponse,
    UsageStatsResponse,
)
from app.payments.service import stripe_service

# Create router with prefix
router = APIRouter(prefix="/payments", tags=["payments"])


@router.get("/subscription", response_model=SubscriptionResponse)
async def get_subscription(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db_session)]
):
    """
    Get the current user's subscription details.
    
    Returns:
        SubscriptionResponse with tier and status
    """
    subscription = stripe_service.get_subscription(current_user.id, db)
    
    if not subscription:
        return SubscriptionResponse(
            tier=SubscriptionTier.FREE.value,
            status=SubscriptionStatus.ACTIVE.value,
            current_period_end=None
        )
    
    return SubscriptionResponse(
        tier=subscription.tier,
        status=subscription.status,
        current_period_end=subscription.current_period_end
    )


@router.post("/checkout", response_model=CheckoutResponse)
async def create_checkout_session(
    request: CheckoutRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db_session)]
):
    """
    Create a Stripe checkout session for subscription upgrade.
    
    Args:
        request: CheckoutRequest with price_id and URLs
        
    Returns:
        CheckoutResponse with checkout URL
    """
    # Validate price_id
    valid_prices = [
        payment_settings.stripe_price_premium_monthly,
        payment_settings.stripe_price_premium_yearly
    ]
    
    if request.price_id not in valid_prices:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid price_id. Must be one of: {valid_prices}"
        )

    try:
        checkout_url = stripe_service.create_checkout_session(
            user_id=current_user.id,
            price_id=request.price_id,
            success_url=request.success_url,
            cancel_url=request.cancel_url,
            db=db
        )
        
        return CheckoutResponse(checkout_url=checkout_url)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment service not configured"
        )


@router.post("/portal", response_model=PortalResponse)
async def create_portal_session(
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db_session)]
):
    """
    Create a Stripe customer portal session.
    
    Allows users to manage/cancel their subscription.
    
    Returns:
        PortalResponse with portal URL
    """
    base_url = str(request.base_url).rstrip("/")
    return_url = f"{base_url}/payments/subscription"
    
    try:
        portal_url = stripe_service.create_portal_session(
            user_id=current_user.id,
            return_url=return_url,
            db=db
        )
        
        return PortalResponse(portal_url=portal_url)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment service not configured"
        )


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    db: Annotated[Session, Depends(get_db_session)]
):
    """
    Handle Stripe webhook events.
    
    This endpoint should be called by Stripe's webhook system.
    """
    payload = await request.body()
    signature = request.headers.get("stripe-signature", "")
    
    try:
        result = stripe_service.handle_webhook(payload, signature, db)
        return result
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Webhook not configured"
        )


@router.get("/limits", response_model=TierLimitsResponse)
async def get_limits_endpoint(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db_session)]
):
    """
    Get the limits for the current user's tier.
    
    Returns:
        TierLimitsResponse with tier and limits
    """
    subscription = stripe_service.get_subscription(current_user.id, db)
    
    tier = subscription.tier if subscription else SubscriptionTier.FREE.value
    limits = get_tier_limits(tier)
    
    return TierLimitsResponse(
        tier=tier,
        limits=limits
    )


@router.get("/usage", response_model=UsageStatsResponse)
async def get_usage_stats(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db_session)]
):
    """
    Get current usage statistics for the user.
    
    Returns:
        UsageStatsResponse with usage and limits
    """
    # Get document count
    documents_count = db.query(Document).filter(
        Document.user_id == current_user.id
    ).count()
    
    # Get subscription for tier
    subscription = stripe_service.get_subscription(current_user.id, db)
    tier = subscription.tier if subscription else SubscriptionTier.FREE.value
    limits = get_tier_limits(tier)
    
    # For vectors, we need to check Pinecone (simplified - could track in DB)
    vectors_count = 0  # This would require querying Pinecone namespace
    
    return UsageStatsResponse(
        documents_count=documents_count,
        vectors_count=vectors_count,
        queries_today=0,  # This would require tracking
        limits=limits
    )
