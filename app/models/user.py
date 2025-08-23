"""
User model definitions.
Defines the data structures for user-related operations.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from uuid import UUID, uuid4


class GameStats(BaseModel):
    """Game statistics structure."""
    games_played: int = 0
    words_learned: int = 0
    correct_guesses: int = 0
    total_guesses: int = 0
    spells_cast: int = 0
    monsters_defeated: int = 0
    highest_streak: int = 0
    current_streak: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON storage."""
        return self.dict()


class UserBase(BaseModel):
    """Base user model with common attributes."""
    login_id: str = Field(..., min_length=1, max_length=255)
    game_stats: Optional[GameStats] = Field(default_factory=GameStats)


class UserCreate(BaseModel):
    """Model for creating a new user (minimal data needed)."""
    login_id: Optional[str] = None  # Will be generated if not provided


class UserInDB(UserBase):
    """User model as stored in database."""
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class UserResponse(BaseModel):
    """User response model for API responses."""
    id: str
    login_id: str
    created_at: datetime
    last_login: Optional[datetime]
    game_stats: GameStats
    
    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    """Login request model."""
    login_id: Optional[str] = None


class LoginResponse(BaseModel):
    """Login response model."""
    success: bool
    message: str
    login_id: str
    user_id: Optional[str] = None
    is_new_user: bool = False
