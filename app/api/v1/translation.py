"""
Translation API routes.
Handles single-word and batch translation endpoints without failing when Supabase is paused.
"""

import logging
from typing import Optional
from fastapi import APIRouter, Header, HTTPException, status

from app.core.config import settings
from app.models.translation import (
    BatchTranslationRequest,
    BatchTranslationResult,
    TranslationRequest,
    TranslationResult,
)
from app.services.translation_service import TranslationService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/translation", tags=["Translation"])

translation_service = TranslationService()

VALID_LANGUAGES = {"fi", "en", "sv", "de", "fr", "es", "ru", "uk", "ja", "zh", "ko"}


@router.post("/translate", response_model=TranslationResult, status_code=status.HTTP_200_OK)
async def translate(
    request: TranslationRequest,
    x_gemini_api_key: Optional[str] = Header(None),
) -> TranslationResult:
    """Translate a single word or short phrase (cached + Gemini Flash-Lite + public fallback)."""
    src = request.original_language.lower().strip()
    tgt = request.translated_language.lower().strip()

    if src not in VALID_LANGUAGES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported source language: {src}")
    if tgt not in VALID_LANGUAGES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported target language: {tgt}")

    result = await translation_service.translate(request, api_key_override=x_gemini_api_key)
    if not result.success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=result.message or "Translation not found")
    return result


@router.post("/translate-batch", response_model=BatchTranslationResult, status_code=status.HTTP_200_OK)
async def translate_batch(
    request: BatchTranslationRequest,
    x_gemini_api_key: Optional[str] = Header(None),
) -> BatchTranslationResult:
    """Translate up to 60 words in one single cheap Flash-Lite JSON call."""
    src = request.original_language.lower().strip()
    tgt = request.translated_language.lower().strip()
    if src not in VALID_LANGUAGES or tgt not in VALID_LANGUAGES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported language code")

    try:
        return await translation_service.translate_batch(request, api_key_override=x_gemini_api_key)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Batch translation error: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Batch translation failed")


@router.get("/languages", status_code=status.HTTP_200_OK)
async def get_supported_languages():
    return {
        "languages": [
            {"code": "fi", "name": "Finnish"},
            {"code": "en", "name": "English"},
            {"code": "sv", "name": "Swedish"},
            {"code": "de", "name": "German"},
            {"code": "fr", "name": "French"},
            {"code": "es", "name": "Spanish"},
            {"code": "ru", "name": "Russian"},
            {"code": "uk", "name": "Ukrainian"},
            {"code": "ja", "name": "Japanese"},
            {"code": "zh", "name": "Chinese"},
            {"code": "ko", "name": "Korean"},
        ]
    }


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    gemini_available = bool(translation_service.gemini_service.api_key)
    return {
        "status": "healthy",
        "service": "translation",
        "gemini_api": "configured" if gemini_available else "not configured",
        "default_model": settings.gemini_default_model,
        "quality_model": settings.gemini_quality_model,
    }
