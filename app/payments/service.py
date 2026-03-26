"""Stripe payment service for subscription management."""

from datetime import datetime, timedelta
from typing import Optional

import stripe as stripe_lib
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models import Subscription, SubscriptionStatus, SubscriptionTier
from app.payments.config import payment_settings


class StripeService:
    """Service for Stripe payment integration."""

    def __init__(self) -> None:
        """Initialize Stripe with API key."""
        self._stripe = None
        if not payment_settings.stripe_api_key:
            # Allow initialization without API key for testing
            return
        
        stripe_lib.api_key = payment_settings.stripe_api_key
        self._stripe = stripe_lib

    def create_customer(
        self,
        user_id: int,
        email: str,
        db: Session
    ) -> str:
        """
        Create a Stripe customer for a user.
        
        Args:
            user_id: The user's ID
            email: The user's email
            db: Database session
            
        Returns:
            Stripe customer ID
        """
        try:
            customer = self._stripe.Customer.create(
                email=email,
                metadata={
                    "user_id": str(user_id)
                }
            )
            
            # Update or create subscription record
            subscription = db.query(Subscription).filter(
                Subscription.user_id == user_id
            ).first()
            
            if subscription:
                subscription.stripe_customer_id = customer.id
            else:
                subscription = Subscription(
                    user_id=user_id,
                    stripe_customer_id=customer.id,
                    tier=SubscriptionTier.FREE.value,
                    status=SubscriptionStatus.ACTIVE.value
                )
                db.add(subscription)
            
            db.commit()
            
            return customer.id
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create Stripe customer: {str(e)}"
            )

    def create_checkout_session(
        self,
        user_id: int,
        price_id: str,
        success_url: str,
        cancel_url: str,
        db: Session
    ) -> str:
        """
        Create a Stripe checkout session for subscription.
        
        Args:
            user_id: The user's ID
            price_id: Stripe price ID
            success_url: URL after successful payment
            cancel_url: URL after cancelled payment
            db: Database session
            
        Returns:
            Stripe checkout session URL
        """
        # Get or create customer
        subscription = db.query(Subscription).filter(
            Subscription.user_id == user_id
        ).first()
        
        if not subscription or not subscription.stripe_customer_id:
            # Need user info
            from app.db.models import User
            user = db.get(User, user_id)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            customer_id = self.create_customer(user_id, user.email, db)
        else:
            customer_id = subscription.stripe_customer_id

        try:
            session = self._stripe.checkout.Session.create(
                customer=customer_id,
                payment_method_types=["card"],
                line_items=[{
                    "price": price_id,
                    "quantity": 1,
                }],
                mode="subscription",
                success_url=success_url,
                cancel_url=cancel_url,
                metadata={
                    "user_id": str(user_id)
                }
            )
            
            return session.url
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create checkout session: {str(e)}"
            )

    def create_portal_session(
        self,
        user_id: int,
        return_url: str,
        db: Session
    ) -> str:
        """
        Create a Stripe customer portal session.
        
        Args:
            user_id: The user's ID
            return_url: URL after leaving portal
            db: Database session
            
        Returns:
            Stripe portal session URL
        """
        subscription = db.query(Subscription).filter(
            Subscription.user_id == user_id
        ).first()
        
        if not subscription or not subscription.stripe_customer_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No Stripe customer found"
            )

        try:
            session = self._stripe.billing_portal.Session.create(
                customer=subscription.stripe_customer_id,
                return_url=return_url
            )
            
            return session.url
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create portal session: {str(e)}"
            )

    def handle_webhook(
        self,
        payload: bytes,
        signature: str,
        db: Session
    ) -> dict:
        """
        Handle Stripe webhook events.
        
        Args:
            payload: Raw webhook payload
            signature: Stripe signature header
            db: Database session
            
        Returns:
            Dict with event type and processing result
        """
        if not payment_settings.stripe_webhook_secret:
            raise ValueError("STRIPE_WEBHOOK_SECRET not configured")

        try:
            event = self._stripe.Webhook.construct_event(
                payload,
                signature,
                payment_settings.stripe_webhook_secret
            )
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid webhook signature"
            )

        # Handle the event
        if event["type"] == "checkout.session.completed":
            session = event["data"]["object"]
            self._handle_checkout_completed(session, db)
            
        elif event["type"] == "customer.subscription.updated":
            subscription = event["data"]["object"]
            self._handle_subscription_updated(subscription, db)
            
        elif event["type"] == "customer.subscription.deleted":
            subscription = event["data"]["object"]
            self._handle_subscription_deleted(subscription, db)
            
        elif event["type"] == "invoice.payment_failed":
            invoice = event["data"]["object"]
            self._handle_payment_failed(invoice, db)

        return {"event": event["type"], "processed": True}

    def _handle_checkout_completed(
        self,
        session: dict,
        db: Session
    ) -> None:
        """Handle successful checkout."""
        user_id = session.get("metadata", {}).get("user_id")
        if not user_id:
            return
        
        user_id = int(user_id)
        subscription_id = session.get("subscription")
        
        subscription = db.query(Subscription).filter(
            Subscription.user_id == user_id
        ).first()
        
        if subscription:
            subscription.stripe_subscription_id = subscription_id
            subscription.status = SubscriptionStatus.ACTIVE.value
            subscription.tier = SubscriptionTier.PREMIUM.value
            
            # Get period end from subscription
            if subscription_id:
                stripe_sub = self._stripe.Subscription.retrieve(subscription_id)
                subscription.current_period_end = datetime.fromtimestamp(
                    stripe_sub.get("current_period_end")
                )
            
            db.commit()

    def _handle_subscription_updated(
        self,
        subscription: dict,
        db: Session
    ) -> None:
        """Handle subscription updates."""
        stripe_sub_id = subscription.get("id")
        
        db_sub = db.query(Subscription).filter(
            Subscription.stripe_subscription_id == stripe_sub_id
        ).first()
        
        if db_sub:
            db_sub.status = subscription.get("status", "active")
            db_sub.current_period_end = datetime.fromtimestamp(
                subscription.get("current_period_end", 0)
            )
            db.commit()

    def _handle_subscription_deleted(
        self,
        subscription: dict,
        db: Session
    ) -> None:
        """Handle subscription cancellation."""
        stripe_sub_id = subscription.get("id")
        
        db_sub = db.query(Subscription).filter(
            Subscription.stripe_subscription_id == stripe_sub_id
        ).first()
        
        if db_sub:
            db_sub.tier = SubscriptionTier.FREE.value
            db_sub.status = SubscriptionStatus.CANCELLED.value
            db_sub.stripe_subscription_id = None
            db.commit()

    def _handle_payment_failed(
        self,
        invoice: dict,
        db: Session
    ) -> None:
        """Handle failed payment."""
        customer_id = invoice.get("customer")
        
        db_sub = db.query(Subscription).filter(
            Subscription.stripe_customer_id == customer_id
        ).first()
        
        if db_sub:
            db_sub.status = SubscriptionStatus.PAST_DUE.value
            db.commit()

    def get_subscription(self, user_id: int, db: Session) -> Optional[Subscription]:
        """Get user's subscription."""
        return db.query(Subscription).filter(
            Subscription.user_id == user_id
        ).first()

    def check_limit(
        self,
        user_id: int,
        limit_type: str,
        current_value: int,
        db: Session
    ) -> bool:
        """
        Check if user is within their tier limits.
        
        Args:
            user_id: The user's ID
            limit_type: Type of limit (e.g., "max_documents", "max_vectors")
            current_value: Current value being checked
            db: Database session
            
        Returns:
            True if within limit, raises HTTPException if exceeded
        """
        subscription = self.get_subscription(user_id, db)
        
        tier = subscription.tier if subscription else SubscriptionTier.FREE.value
        limits = payment_settings.premium_tier_limits if tier == SubscriptionTier.PREMIUM.value else payment_settings.free_tier_limits
        
        limit = limits.get(limit_type)
        
        if limit == -1:  # Unlimited
            return True
            
        if current_value >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "LIMIT_EXCEEDED",
                    "message": f"Maximum {limit_type} ({limit}) reached for your tier",
                    "hint": "Upgrade to premium for higher limits"
                }
            )
        
        return True


# Singleton instance
stripe_service = StripeService()
