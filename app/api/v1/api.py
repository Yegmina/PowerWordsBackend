"""
Main API router for v1 endpoints.
Combines all v1 API routes.
"""

from fastapi import APIRouter
from app.api.v1 import auth, translation

# Create the main v1 API router
api_router = APIRouter(prefix="/api/v1")

# Include all route modules
api_router.include_router(auth.router)
api_router.include_router(translation.router)
