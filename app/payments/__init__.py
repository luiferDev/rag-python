"""Payments module for Stripe subscription management."""

from app.payments.router import router as payments_router

__all__ = ["payments_router"]
