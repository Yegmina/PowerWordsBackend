"""
Authentication service module.
Handles user authentication and login logic.
"""

import secrets
import string
from typing import Optional, Tuple
import logging
from app.repositories.user_repository import UserRepository
from app.models.user import LoginResponse, UserInDB

logger = logging.getLogger(__name__)


class AuthService:
    """Service for handling authentication operations."""
    
    def __init__(self):
        """Initialize the authentication service."""
        self.user_repository = UserRepository()
    
    @staticmethod
    def generate_login_id(length: int = 12) -> str:
        """Generate a unique login ID for new users."""
        # Use alphanumeric characters for the login ID
        alphabet = string.ascii_letters + string.digits
        login_id = ''.join(secrets.choice(alphabet) for _ in range(length))
        return login_id
    
    async def handle_login(self, login_id: Optional[str]) -> LoginResponse:
        """
        Handle user login logic.
        
        If login_id is provided:
            - Check if user exists, update last login if yes
            - Return error if user doesn't exist
        If login_id is not provided:
            - Generate new login_id
            - Create new user
            - Return success with new login_id
        """
        try:
            if login_id:
                # User provided a login ID, check if they exist
                user = await self.user_repository.get_user_by_login_id(login_id)
                
                if user:
                    # User exists, update last login
                    await self.user_repository.update_last_login(str(user.id))
                    
                    return LoginResponse(
                        success=True,
                        message="Login successful",
                        login_id=user.login_id,
                        user_id=str(user.id),
                        is_new_user=False
                    )
                else:
                    # User doesn't exist
                    return LoginResponse(
                        success=False,
                        message="User not found. Invalid login ID.",
                        login_id=login_id,
                        user_id=None,
                        is_new_user=False
                    )
            else:
                # No login ID provided, create new user
                new_login_id = await self._create_unique_login_id()
                
                # Create the new user
                new_user = await self.user_repository.create_user(new_login_id)
                
                if new_user:
                    return LoginResponse(
                        success=True,
                        message="New user created successfully",
                        login_id=new_user.login_id,
                        user_id=str(new_user.id),
                        is_new_user=True
                    )
                else:
                    return LoginResponse(
                        success=False,
                        message="Failed to create new user",
                        login_id="",
                        user_id=None,
                        is_new_user=False
                    )
                    
        except Exception as e:
            logger.error(f"Error in handle_login: {str(e)}")
            return LoginResponse(
                success=False,
                message=f"An error occurred during login: {str(e)}",
                login_id=login_id or "",
                user_id=None,
                is_new_user=False
            )
    
    async def _create_unique_login_id(self) -> str:
        """Generate a unique login ID that doesn't exist in the database."""
        max_attempts = 10
        
        for _ in range(max_attempts):
            login_id = self.generate_login_id()
            
            # Check if this login ID already exists
            existing_user = await self.user_repository.get_user_by_login_id(login_id)
            
            if not existing_user:
                return login_id
        
        # If we couldn't generate a unique ID after max attempts, raise an error
        raise ValueError("Failed to generate unique login ID after multiple attempts")
