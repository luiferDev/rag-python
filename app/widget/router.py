"""Widget router for frontend widget configuration and theme endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user, get_db_session
from app.db.models import User


# Create router with prefix
router = APIRouter(prefix="/widget", tags=["widget"])


class WidgetConfigResponse(BaseModel):
    """Response body for widget configuration."""

    site_name: str = Field(default="RAG Assistant", description="Site name displayed in widget")
    welcome_message: str = Field(default="Hi! How can I help you today?", description="Welcome message")
    api_base_url: str = Field(default="/api", description="Base API URL")
    features: dict = Field(default_factory=dict, description="Enabled features")
    theme: Optional[dict] = Field(None, description="Theme configuration")


class WidgetThemeRequest(BaseModel):
    """Request body for updating widget theme."""

    primary_color: Optional[str] = Field(None, description="Primary brand color")
    secondary_color: Optional[str] = Field(None, description="Secondary brand color")
    font_family: Optional[str] = Field(None, description="Custom font family")
    custom_css: Optional[str] = Field(None, description="Custom CSS overrides")


class WidgetThemeResponse(BaseModel):
    """Response body for widget theme."""

    theme: str = Field(default="default", description="Theme name")
    colors: dict = Field(default_factory=dict, description="Theme colors")
    font_family: Optional[str] = Field(None, description="Font family")
    is_premium: bool = Field(default=False, description="Whether premium theme is active")


class WidgetAnalyticsRequest(BaseModel):
    """Request body for widget analytics events."""

    event: str = Field(..., description="Event type")
    metadata: dict = Field(default_factory=dict, description="Event metadata")
    session_id: Optional[str] = Field(None, description="Session ID")


@router.get("/config", response_model=WidgetConfigResponse)
async def get_widget_config(
    site_id: Optional[str] = None,
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Get widget configuration.
    
    Returns configuration for the chat widget including site name,
    welcome message, API endpoints, and feature flags.
    
    Args:
        site_id: Optional site identifier (for multi-tenant setup)
        current_user: Optional authenticated user
        
    Returns:
        WidgetConfigResponse with widget configuration
    """
    # Base configuration
    config = WidgetConfigResponse(
        site_name="RAG Assistant",
        welcome_message="Hi! How can I help you today?",
        api_base_url="/api",
        features={
            "rag_enabled": True,
            "auth_required": False,
            "file_upload": False,
            "voice_input": False
        }
    )
    
    # If authenticated, include user-specific settings
    if current_user:
        config.site_name = f"{current_user.email.split('@')[0]}'s Assistant"
        config.features["auth_required"] = True
        config.features["file_upload"] = True
    
    return config


@router.get("/theme", response_model=WidgetThemeResponse)
async def get_widget_theme(
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Get widget theme configuration.
    
    Returns theme settings based on user subscription tier.
    Premium users get custom theming options.
    
    Args:
        current_user: Optional authenticated user
        
    Returns:
        WidgetThemeResponse with theme configuration
    """
    # Default theme for anonymous users
    default_response = WidgetThemeResponse(
        theme="default",
        colors={
            "primary": "#667eea",
            "secondary": "#764ba2"
        },
        is_premium=False
    )
    
    # Check if user is authenticated
    if not current_user:
        return default_response
    
    # For authenticated users, check subscription status
    # In a real implementation, this would check the subscription tier
    # For now, return premium theme for authenticated users
    return WidgetThemeResponse(
        theme="premium",
        colors={
            "primary": "#667eea",
            "secondary": "#764ba2"
        },
        font_family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        is_premium=True
    )


@router.post("/theme", response_model=WidgetThemeResponse)
async def update_widget_theme(
    request: WidgetThemeRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Update widget theme for premium users.
    
    Allows authenticated users to customize their widget appearance.
    Only available for premium subscription tiers.
    
    Args:
        request: WidgetThemeRequest with theme updates
        current_user: Current authenticated user
        
    Returns:
        WidgetThemeResponse with updated theme
        
    Raises:
        HTTPException: If user doesn't have premium subscription
    """
    # TODO: Check user's subscription status before allowing theme updates
    # For now, allow for any authenticated user
    
    colors = {}
    if request.primary_color:
        colors["primary"] = request.primary_color
    if request.secondary_color:
        colors["secondary"] = request.secondary_color
    
    return WidgetThemeResponse(
        theme="custom",
        colors=colors,
        font_family=request.font_family,
        is_premium=True
    )


@router.post("/analytics")
async def report_widget_event(
    request: WidgetAnalyticsRequest,
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Report widget analytics events.
    
    Collects usage analytics from the widget including:
    - Session starts and ends
    - Message sent
    - Errors encountered
    - Feature usage
    
    Args:
        request: WidgetAnalyticsRequest with event details
        current_user: Optional authenticated user
        
    Returns:
        Success message
    """
    # In a real implementation, store analytics data
    # For now, just acknowledge receipt
    return {"status": "recorded", "event": request.event}