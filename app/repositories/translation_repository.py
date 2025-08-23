"""
Translation repository for database operations.
Handles all translation-related database interactions.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import uuid4
import logging
from app.database.connection import db
from app.models.translation import TranslationEntry, WordNormalizer

logger = logging.getLogger(__name__)


class TranslationRepository:
    """Repository for translation-related database operations."""
    
    def __init__(self):
        """Initialize the translation repository."""
        self.client = db.client
    
    def _get_table_name(self, source_lang: str, target_lang: str) -> str:
        """Generate table name for language pair."""
        return f"translations_{source_lang}_{target_lang}"
    
    async def ensure_translation_table(self, source_lang: str, target_lang: str) -> bool:
        """
        Ensure translation table exists for language pair.
        Creates table if it doesn't exist.
        """
        table_name = self._get_table_name(source_lang, target_lang)
        
        try:
            # Try to query the table to check if it exists
            self.client.table(table_name).select("id").limit(1).execute()
            return True
        except Exception as e:
            logger.info(f"Table {table_name} might not exist, attempting to create...")
            # In a real implementation, you would create the table here
            # For now, we'll assume the table is created via Supabase dashboard
            # or migration scripts
            logger.warning(f"Table creation not implemented. Please create {table_name} table manually.")
            return False
    
    async def find_translations(
        self, 
        source_lang: str, 
        target_lang: str, 
        word: str,
        context: Optional[str] = None,
        limit: int = 10
    ) -> List[TranslationEntry]:
        """
        Find translations for a word with various normalization attempts.
        Returns list of TranslationEntry objects.
        """
        table_name = self._get_table_name(source_lang, target_lang)
        translations = []
        
        try:
            # Get all normalized versions of the word
            normalized_versions = WordNormalizer.normalize_steps(word)
            
            for normalized_word in normalized_versions:
                # Query for this normalized version
                query = self.client.table(table_name)\
                    .select("*")\
                    .eq("source_word", normalized_word)\
                    .limit(limit)
                
                response = query.execute()
                
                if response.data:
                    # Convert to TranslationEntry objects
                    for item in response.data:
                        translations.append(self._dict_to_translation_entry(item))
                    
                    # If we found translations, stop searching
                    break
            
            return translations
            
        except Exception as e:
            logger.error(f"Error finding translations: {str(e)}")
            return []
    
    async def add_translation(
        self,
        source_lang: str,
        target_lang: str,
        source_word: str,
        target_word: str,
        created_by: str,
        context: Optional[str] = None,
        is_verified: bool = False
    ) -> Optional[TranslationEntry]:
        """Add a new translation to the database."""
        table_name = self._get_table_name(source_lang, target_lang)
        
        try:
            translation_data = {
                "id": str(uuid4()),
                "source_word": source_word.lower(),  # Store in lowercase for consistency
                "target_word": target_word,
                "usage_count": 0,
                "context": context,
                "priority": 0,
                "created_at": datetime.utcnow().isoformat(),
                "created_by": created_by,
                "is_verified": is_verified
            }
            
            response = self.client.table(table_name).insert(translation_data).execute()
            
            if response.data:
                return self._dict_to_translation_entry(response.data[0])
            
            return None
            
        except Exception as e:
            logger.error(f"Error adding translation: {str(e)}")
            return None
    
    async def increment_usage_count(
        self,
        source_lang: str,
        target_lang: str,
        translation_id: str
    ) -> bool:
        """Increment the usage count for a translation."""
        table_name = self._get_table_name(source_lang, target_lang)
        
        try:
            # First get current count
            response = self.client.table(table_name)\
                .select("usage_count")\
                .eq("id", translation_id)\
                .execute()
            
            if response.data:
                current_count = response.data[0].get("usage_count", 0)
                
                # Update with incremented count
                update_response = self.client.table(table_name)\
                    .update({"usage_count": current_count + 1})\
                    .eq("id", translation_id)\
                    .execute()
                
                return bool(update_response.data)
            
            return False
            
        except Exception as e:
            logger.error(f"Error incrementing usage count: {str(e)}")
            return False
    
    async def check_translation_exists(
        self,
        source_lang: str,
        target_lang: str,
        source_word: str,
        target_word: str
    ) -> bool:
        """Check if a specific translation already exists."""
        table_name = self._get_table_name(source_lang, target_lang)
        
        try:
            response = self.client.table(table_name)\
                .select("id")\
                .eq("source_word", source_word.lower())\
                .eq("target_word", target_word)\
                .execute()
            
            return bool(response.data)
            
        except Exception as e:
            logger.error(f"Error checking translation existence: {str(e)}")
            return False
    
    def _dict_to_translation_entry(self, data: Dict[str, Any]) -> TranslationEntry:
        """Convert database dictionary to TranslationEntry model."""
        # Parse timestamps
        if data.get("created_at"):
            data["created_at"] = datetime.fromisoformat(
                data["created_at"].replace("Z", "+00:00")
            )
        
        return TranslationEntry(**data)
