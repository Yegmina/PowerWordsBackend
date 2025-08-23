"""
Book model definitions.
Defines data structures for AI-generated books.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from uuid import UUID, uuid4


class BookGenerationRequest(BaseModel):
    """Request model for generating an AI book."""
    language: str = Field(..., min_length=2, max_length=10)
    user_id: str = Field(..., min_length=1)
    difficulty: Optional[str] = Field(None, max_length=20)
    topic: Optional[str] = Field(None, max_length=100)
    style: Optional[str] = Field(None, max_length=100)
    additional_prompt: Optional[str] = Field(None, max_length=500)

    @validator('language')
    def validate_language(cls, v):
        return v.lower()


class BookInDB(BaseModel):
    """Model representing a book stored in the database."""
    id: UUID = Field(default_factory=uuid4)
    user_id: str
    language: str
    title: str
    content: str
    difficulty: Optional[str] = None
    topic: Optional[str] = None
    style: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        from_attributes = True

    def to_dict(self) -> Dict[str, Any]:
        data = self.dict()
        data['id'] = str(data['id'])
        data['created_at'] = data['created_at'].isoformat()
        return data


class BookResponse(BaseModel):
    """Response model returned to the client."""
    success: bool
    book_id: str
    title: str
    content: str


class BookInfoResponse(BaseModel):
    """Response model for retrieving book information."""
    book_id: str
    language: str
    title: str
    content: str
    difficulty: Optional[str] = None
    topic: Optional[str] = None
    style: Optional[str] = None
    created_at: datetime
