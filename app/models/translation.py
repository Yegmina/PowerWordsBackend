"""
Translation model definitions.
Defines data structures for translation operations.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator
from uuid import UUID
import re


class TranslationRequest(BaseModel):
    """Model for translation request from frontend."""
    original_language: str = Field(..., min_length=2, max_length=10)
    translated_language: str = Field(..., min_length=2, max_length=10)
    word: str = Field(..., min_length=1, max_length=500)
    context: Optional[str] = Field(None, max_length=2000)
    user_id: str = Field(..., min_length=1)
    
    @validator('original_language', 'translated_language')
    def validate_language_code(cls, v):
        """Validate language codes are lowercase."""
        return v.lower()
    
    @validator('word')
    def validate_word(cls, v):
        """Trim whitespace from word."""
        return v.strip()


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
    
    class Config:
        from_attributes = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database storage."""
        data = self.dict()
        if data.get('id'):
            data['id'] = str(data['id'])
        if data.get('created_by'):
            data['created_by'] = str(data['created_by'])
        if data.get('created_at'):
            data['created_at'] = data['created_at'].isoformat()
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
        """
        Generate normalized versions of a word in order of preference.
        Returns list of normalized versions to try.
        """
        normalized_versions = [word]  # Original
        
        # Step 1: Lowercase
        lowercase = word.lower()
        if lowercase != word:
            normalized_versions.append(lowercase)
        
        # Step 2: Remove all symbols except hyphen
        symbols_removed = re.sub(r'[^\w\s-]', '', lowercase)
        if symbols_removed != lowercase and symbols_removed not in normalized_versions:
            normalized_versions.append(symbols_removed)
        
        # Step 3: Remove all spaces
        no_spaces = symbols_removed.replace(' ', '')
        if no_spaces != symbols_removed and no_spaces not in normalized_versions:
            normalized_versions.append(no_spaces)
        
        # Step 4: Remove hyphens
        no_hyphens = no_spaces.replace('-', '')
        if no_hyphens != no_spaces and no_hyphens not in normalized_versions:
            normalized_versions.append(no_hyphens)
        
        return normalized_versions


class TranslationPriority:
    """Utility class for calculating translation priority."""
    
    VERIFIED_BONUS = 1000000  # Ensures verified always on top
    CONTEXT_MATCH_BONUS = 10000
    
    @staticmethod
    def calculate_priority(
        entry: TranslationEntry,
        user_context: Optional[str] = None,
        exact_context_match: bool = False
    ) -> int:
        """
        Calculate priority score for a translation entry.
        Higher score = higher priority.
        """
        score = entry.priority  # Base priority
        
        # Add usage count to score
        score += entry.usage_count
        
        # Verified translations get massive bonus
        if entry.is_verified:
            score += TranslationPriority.VERIFIED_BONUS
        
        # Context matching bonus (will be enhanced with embeddings later)
        if user_context and entry.context:
            if exact_context_match:
                score += TranslationPriority.CONTEXT_MATCH_BONUS
        
        return score
