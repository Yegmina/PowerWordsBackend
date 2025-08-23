"""
Authentication API routes.
Handles all authentication-related endpoints.
"""

from fastapi import APIRouter, HTTPException, status
import logging
from app.models.user import LoginRequest, LoginResponse
from app.services.auth_service import AuthService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])

# Initialize the auth service
auth_service = AuthService()


@router.post("/login", response_model=LoginResponse, status_code=status.HTTP_200_OK)
async def login(request: LoginRequest) -> LoginResponse:
    """
    Handle user login.
    
    - If login_id is provided: Check if user exists and return success/failure
    - If login_id is not provided: Create new user with generated login_id
    
    Args:
        request: LoginRequest containing optional login_id
    
    Returns:
        LoginResponse with success status, message, and login_id
    """
    try:
        logger.info(f"Login request received with login_id: {request.login_id}")
        
        # Call the auth service to handle login logic
        response = await auth_service.handle_login(request.login_id)
        
        if not response.success:
            # Return appropriate HTTP status based on the error
            if "not found" in response.message.lower():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=response.message
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=response.message
                )
        
        logger.info(f"Login successful for login_id: {response.login_id}")
        return response
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error in login endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during login"
        )


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    """
    Health check endpoint for the authentication service.
    
    Returns:
        Dict with service status
    """
    return {
        "status": "healthy",
        "service": "authentication"
    }
