"""
User repository for database operations.
Handles all user-related database interactions.
"""

from typing import Optional, Dict, Any
from datetime import datetime
from uuid import uuid4
import logging
from app.database.connection import db
from app.models.user import UserInDB, GameStats

logger = logging.getLogger(__name__)


class UserRepository:
    """Repository for user-related database operations."""
    
    def __init__(self):
        """Initialize the user repository."""
        self.table_name = "users"
        self.client = db.client
    
    async def create_user(self, login_id: str) -> Optional[UserInDB]:
        """Create a new user in the database."""
        try:
            user_data = {
                "id": str(uuid4()),
                "login_id": login_id,
                "created_at": datetime.utcnow().isoformat(),
                "last_login": datetime.utcnow().isoformat(),
                "game_stats": GameStats().to_dict()
            }
            
            response = self.client.table(self.table_name).insert(user_data).execute()
            
            if response.data:
                user_dict = response.data[0]
                return self._dict_to_user(user_dict)
            
            return None
            
        except Exception as e:
            logger.error(f"Error creating user: {str(e)}")
            raise
    
    async def get_user_by_login_id(self, login_id: str) -> Optional[UserInDB]:
        """Get a user by their login ID."""
        try:
            response = self.client.table(self.table_name)\
                .select("*")\
                .eq("login_id", login_id)\
                .execute()
            
            if response.data and len(response.data) > 0:
                return self._dict_to_user(response.data[0])
            
            return None
            
        except Exception as e:
            logger.error(f"Error fetching user by login_id: {str(e)}")
            raise
    
    async def get_user_by_id(self, user_id: str) -> Optional[UserInDB]:
        """Get a user by their UUID."""
        try:
            response = self.client.table(self.table_name)\
                .select("*")\
                .eq("id", user_id)\
                .execute()
            
            if response.data and len(response.data) > 0:
                return self._dict_to_user(response.data[0])
            
            return None
            
        except Exception as e:
            logger.error(f"Error fetching user by id: {str(e)}")
            raise
    
    async def update_last_login(self, user_id: str) -> bool:
        """Update the user's last login timestamp."""
        try:
            response = self.client.table(self.table_name)\
                .update({"last_login": datetime.utcnow().isoformat()})\
                .eq("id", user_id)\
                .execute()
            
            return bool(response.data)
            
        except Exception as e:
            logger.error(f"Error updating last login: {str(e)}")
            raise
    
    async def update_game_stats(self, user_id: str, game_stats: GameStats) -> bool:
        """Update the user's game statistics."""
        try:
            response = self.client.table(self.table_name)\
                .update({"game_stats": game_stats.to_dict()})\
                .eq("id", user_id)\
                .execute()
            
            return bool(response.data)
            
        except Exception as e:
            logger.error(f"Error updating game stats: {str(e)}")
            raise
    
    def _dict_to_user(self, user_dict: Dict[str, Any]) -> UserInDB:
        """Convert a dictionary from the database to a UserInDB model."""
        # Parse timestamps
        if user_dict.get("created_at"):
            user_dict["created_at"] = datetime.fromisoformat(
                user_dict["created_at"].replace("Z", "+00:00")
            )
        
        if user_dict.get("last_login"):
            user_dict["last_login"] = datetime.fromisoformat(
                user_dict["last_login"].replace("Z", "+00:00")
            )
        
        # Parse game stats
        if user_dict.get("game_stats"):
            user_dict["game_stats"] = GameStats(**user_dict["game_stats"])
        else:
            user_dict["game_stats"] = GameStats()
        
        return UserInDB(**user_dict)
