"""
Book model definitions for AI Story Generation, Photo/Camera Page OCR, and Text Enhancement.
Compatible with both Pydantic v1 and Pydantic v2.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field


class VocabPair(BaseModel):
    """Word and translation pair extracted from a generated or scanned page."""
    word: str
    translation: str


class BookGenerationRequest(BaseModel):
    """Request model for generating an AI book."""
    language: str = Field("fi", min_length=2, max_length=10)
    user_id: str = Field("guest", min_length=1)
    difficulty: Optional[str] = Field("A2", max_length=20)
    topic: Optional[str] = Field(None, max_length=160)
    style: Optional[str] = Field(None, max_length=120)
    additional_prompt: Optional[str] = Field(None, max_length=800)
    model_tier: Optional[str] = Field("cheap", max_length=32)  # "cheap" (Flash-Lite) or "gemini4"
    word_count: Optional[int] = Field(260, ge=60, le=800)


class BookFromImageRequest(BaseModel):
    """Request model for turning a photographed book page / screenshot into interactive reading material."""
    image_base64: str = Field(..., min_length=20)
    mime_type: Optional[str] = Field("image/jpeg", max_length=50)
    language: str = Field("fi", min_length=2, max_length=10)
    translation_language: str = Field("en", min_length=2, max_length=10)
    mode: Optional[str] = Field("exact", max_length=32)  # "exact", "simplify", "translate_to_target"
    difficulty: Optional[str] = Field("A2", max_length=20)
    custom_title: Optional[str] = Field(None, max_length=160)
    additional_prompt: Optional[str] = Field(None, max_length=500)
    model_tier: Optional[str] = Field("cheap", max_length=32)  # "cheap" or "gemini4"
    user_id: Optional[str] = Field("guest", max_length=128)


class BookEnhanceTextRequest(BaseModel):
    """Request model for AI-cleaning, simplifying, or translating imported file/clipboard text."""
    raw_text: str = Field(..., min_length=5, max_length=25000)
    language: str = Field("fi", min_length=2, max_length=10)
    translation_language: str = Field("en", min_length=2, max_length=10)
    mode: Optional[str] = Field("clean", max_length=32)  # "clean", "simplify", "translate_to_target"
    difficulty: Optional[str] = Field("A2", max_length=20)
    custom_title: Optional[str] = Field(None, max_length=160)
    model_tier: Optional[str] = Field("cheap", max_length=32)
    user_id: Optional[str] = Field("guest", max_length=128)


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

    def to_dict(self) -> Dict[str, Any]:
        raw = self.model_dump() if hasattr(self, "model_dump") else self.dict()
        raw["id"] = str(raw["id"])
        if isinstance(raw.get("created_at"), datetime):
            raw["created_at"] = raw["created_at"].isoformat()
        return raw


class BookResponse(BaseModel):
    """Response model returned to Unity client (backward-compatible + enriched)."""
    success: bool
    book_id: str
    title: str
    content: str
    summary: Optional[str] = ""
    model_used: Optional[str] = ""
    source_type: Optional[str] = "ai_generated"
    vocabulary: List[VocabPair] = Field(default_factory=list)


class BookInfoResponse(BaseModel):
    """Response model for retrieving book information by ID."""
    book_id: str
    language: str
    title: str
    content: str
    difficulty: Optional[str] = None
    topic: Optional[str] = None
    style: Optional[str] = None
    created_at: datetime
    model_used: Optional[str] = ""
    vocabulary: List[VocabPair] = Field(default_factory=list)
