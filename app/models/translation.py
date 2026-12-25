"""
Translation model definitions (single-word and batch translation).
Compatible with both Pydantic v1 and Pydantic v2.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
import re
from pydantic import BaseModel, Field


class TranslationRequest(BaseModel):
    """Model for translation request from frontend."""
    original_language: str = Field(..., min_length=2, max_length=10)
    translated_language: str = Field(..., min_length=2, max_length=10)
    word: str = Field(..., min_length=1, max_length=500)
    context: Optional[str] = Field(None, max_length=2000)
    user_id: str = Field("guest", min_length=1)


class BatchTranslationRequest(BaseModel):
    """Model for translating up to 60 words in one cheap Flash-Lite call."""
    original_language: str = Field("fi", min_length=2, max_length=10)
    translated_language: str = Field("en", min_length=2, max_length=10)
    words: List[str] = Field(..., min_items=1, max_items=80)
    context: Optional[str] = Field(None, max_length=1000)
    user_id: Optional[str] = Field("guest")


class BatchTranslationItem(BaseModel):
    word: str
    translation: str


class BatchTranslationResult(BaseModel):
    success: bool
    source_language: str
    target_language: str
    model_used: Optional[str] = ""
    items: List[BatchTranslationItem] = Field(default_factory=list)


class TranslationEntry(BaseModel):
    """Model for a translation entry in the database."""
    id: Optional[UUID] = None
    source_word: str
    target_word: str
    usage_count: int = 0
    context: Optional[str] = None
    priority: int = 0
    created_at: Optional[datetime] = None
    created_by: Optional[UUID] = None
    is_verified: bool = False

    def to_dict(self) -> Dict[str, Any]:
        data = self.model_dump() if hasattr(self, "model_dump") else self.dict()
        if data.get("id"):
            data["id"] = str(data["id"])
        if data.get("created_by"):
            data["created_by"] = str(data["created_by"])
        if isinstance(data.get("created_at"), datetime):
            data["created_at"] = data["created_at"].isoformat()
        return data


class TranslationResult(BaseModel):
    """Model for translation response."""
    success: bool
    translations: List[str] = Field(default_factory=list)
    source_word: str
    source_language: str
    target_language: str
    message: Optional[str] = None


class WordNormalizer:
    """Utility class for word normalization steps."""

    @staticmethod
    def normalize_steps(word: str) -> List[str]:
        normalized_versions = [word]
        lowercase = word.lower()
        if lowercase != word:
            normalized_versions.append(lowercase)
        symbols_removed = re.sub(r"[^\w\s-]", "", lowercase)
        if symbols_removed != lowercase and symbols_removed not in normalized_versions:
            normalized_versions.append(symbols_removed)
        no_spaces = symbols_removed.replace(" ", "")
        if no_spaces != symbols_removed and no_spaces not in normalized_versions:
            normalized_versions.append(no_spaces)
        no_hyphens = no_spaces.replace("-", "")
        if no_hyphens != no_spaces and no_hyphens not in normalized_versions:
            normalized_versions.append(no_hyphens)
        return [v for v in normalized_versions if v]


class TranslationPriority:
    """Utility class for calculating translation priority."""

    VERIFIED_BONUS = 1000000
    CONTEXT_MATCH_BONUS = 10000

    @staticmethod
    def calculate_priority(
        entry: TranslationEntry,
        user_context: Optional[str] = None,
        exact_context_match: bool = False,
    ) -> int:
        score = entry.priority + entry.usage_count
        if entry.is_verified:
            score += TranslationPriority.VERIFIED_BONUS
        if user_context and entry.context and exact_context_match:
            score += TranslationPriority.CONTEXT_MATCH_BONUS
        return score
