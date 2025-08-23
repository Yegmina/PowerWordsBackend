"""
Gemini API service for AI-powered translations.
Handles integration with Google's Gemini API.
"""

import json
import logging
from typing import Optional, Dict, Any
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


class GeminiService:
    """Service for interacting with Gemini API."""
    
    # Gemini API endpoint
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-lite:generateContent"
    
    def __init__(self):
        """Initialize the Gemini service."""
        self.api_key = settings.gemini_api_key
        if not self.api_key:
            logger.warning("Gemini API key not configured")
    
    async def translate_word(
        self,
        word: str,
        source_language: str,
        target_language: str,
        context: Optional[str] = None
    ) -> Optional[str]:
        """
        Translate a word using Gemini API.
        Returns the translation or None if failed.
        """
        if not self.api_key:
            logger.error("Gemini API key not available")
            return None
        
        try:
            # Construct the prompt
            prompt = self._build_translation_prompt(
                word, source_language, target_language, context
            )
            
            # Prepare the request
            headers = {
                "Content-Type": "application/json",
            }
            
            params = {
                "key": self.api_key
            }
            
            data = {
                "contents": [{
                    "parts": [{
                        "text": prompt
                    }]
                }],
                "generationConfig": {
                    "temperature": 0.1,  # Low temperature for consistent translations
                    "maxOutputTokens": 50,  # Short response expected
                }
            }
            
            # Make the API call
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.BASE_URL,
                    headers=headers,
                    params=params,
                    json=data,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    result = response.json()
                    translation = self._extract_translation(result)
                    return translation
                else:
                    logger.error(f"Gemini API error: {response.status_code} - {response.text}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error calling Gemini API: {str(e)}")
            return None
    
    def _build_translation_prompt(
        self,
        word: str,
        source_language: str,
        target_language: str,
        context: Optional[str] = None
    ) -> str:
        """Build the translation prompt for Gemini."""
        language_names = {
            'fi': 'Finnish',
            'en': 'English',
            'sv': 'Swedish',
            'de': 'German',
            'fr': 'French',
            'es': 'Spanish',
            'ru': 'Russian',
            'ja': 'Japanese',
            'zh': 'Chinese',
            'ko': 'Korean'
        }
        
        source_name = language_names.get(source_language, source_language.upper())
        target_name = language_names.get(target_language, target_language.upper())
        
        prompt = f"""Translate the following word from {source_name} to {target_name}.
        
Word to translate: "{word}"
"""
        
        if context:
            prompt += f"\nContext: {context}\n"
        
        prompt += """
IMPORTANT: Respond with ONLY the translation, nothing else. 
- No explanations
- No quotes
- No punctuation unless part of the translation
- If multiple meanings exist, provide only the most common/appropriate one based on context
- If no context provided, use the most common translation

Translation:"""
        
        return prompt
    
    def _extract_translation(self, api_response: Dict[str, Any]) -> Optional[str]:
        """Extract the translation from Gemini API response."""
        try:
            # Navigate through the response structure
            candidates = api_response.get("candidates", [])
            if not candidates:
                return None
            
            content = candidates[0].get("content", {})
            parts = content.get("parts", [])
            
            if not parts:
                return None
            
            # Get the text and clean it
            translation = parts[0].get("text", "").strip()
            
            # Remove any quotes that might have been added
            translation = translation.strip('"\'')
            
            # If response contains multiple lines, take only the first
            if '\n' in translation:
                translation = translation.split('\n')[0].strip()
            
            return translation if translation else None
            
        except Exception as e:
            logger.error(f"Error extracting translation from response: {str(e)}")
            return None
    
    async def validate_api_key(self) -> bool:
        """Validate if the Gemini API key is working."""
        if not self.api_key:
            return False
        
        try:
            # Try a simple translation
            result = await self.translate_word("test", "en", "fi")
            return result is not None
        except Exception:
            return False

    async def generate_translation(self, word: str, source_lang: str, target_lang: str, context: str = None) -> str:
        """
        Generate a translation for a word using Gemini API.
        Returns the translated text.
        """
        if not self.api_key:
            raise ValueError("Gemini API key is not configured.")

        prompt = self._build_translation_prompt(word, source_lang, target_lang, context)
        translation_text = await self.generate_content(prompt)
        return translation_text

    # ------------------------------------------------------------------
    # Generic content generation (e.g., AI books)
    # ------------------------------------------------------------------

    async def generate_content(self, prompt: str) -> str:
        """Send an arbitrary prompt to Gemini and return raw text."""
        if not self.api_key:
            raise ValueError("Gemini API key is not configured.")

        headers = {"Content-Type": "application/json"}
        payload = {
            "contents": [
                {"parts": [{"text": prompt}]}
            ]
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.BASE_URL}?key={self.api_key}",
                    json=payload,
                    headers=headers,
                    timeout=60.0,
                )
                response.raise_for_status()
                data = response.json()
                if "candidates" in data and data["candidates"]:
                    text_parts = []
                    for part in data["candidates"][0].get("content", {}).get("parts", []):
                        if "text" in part:
                            text_parts.append(part["text"].strip())
                    return "\n".join(text_parts)
                raise ValueError("Gemini response missing content")
        except httpx.HTTPStatusError as e:
            logger.error(f"Gemini API HTTP error: {e.response.status_code} - {e.response.text}")
            raise ValueError(f"Gemini API error: {e.response.status_code} - {e.response.text}")
        except httpx.RequestError as e:
            logger.error(f"Gemini API request error: {e}")
            raise ValueError(f"Gemini API request failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected Gemini API error: {e}")
            raise
