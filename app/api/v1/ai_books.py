"""
AI Books & Multimodal Page Scanner API routes.
Supports AI story generation, Photo/Camera page OCR -> reading material,
imported text enhancement, and active Gemini model inspection.
"""

import base64
import logging
from typing import Optional
from fastapi import APIRouter, File, Form, Header, HTTPException, UploadFile, status

from app.core.config import settings
from app.models.book import (
    BookEnhanceTextRequest,
    BookFromImageRequest,
    BookGenerationRequest,
    BookInfoResponse,
    BookResponse,
)
from app.services.book_service import BookService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ai-books", tags=["AI Books & Page Scanner"])

book_service = BookService()


@router.get("/models/available", status_code=status.HTTP_200_OK)
async def get_available_models():
    """Return configured and discovered Gemini 4 / Flash-Lite candidate chains."""
    cheap_chain = await book_service.gemini_service.get_candidate_chain("cheap")
    gemini4_chain = await book_service.gemini_service.get_candidate_chain("gemini4")
    return {
        "configured": bool(book_service.gemini_service.api_key),
        "default_cheap_model": settings.gemini_default_model,
        "default_quality_model": settings.gemini_quality_model,
        "cheap_candidates": cheap_chain[:6],
        "gemini4_candidates": gemini4_chain[:6],
    }


@router.post("/generate", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
async def generate_book(
    request: BookGenerationRequest,
    x_gemini_api_key: Optional[str] = Header(None),
):
    """Generate a new AI-powered short book using Gemini Flash-Lite or Gemini 4."""
    try:
        return await book_service.generate_book(request, api_key_override=x_gemini_api_key)
    except ValueError as e:
        logger.warning(f"Book generation validation/AI error: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error generating book: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal error generating book")


@router.post("/from-image", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
async def create_book_from_image(
    request: BookFromImageRequest,
    x_gemini_api_key: Optional[str] = Header(None),
):
    """Turn a photographed book page / screenshot (base64 JPEG/PNG) into interactive reading material."""
    try:
        return await book_service.create_book_from_image(request, api_key_override=x_gemini_api_key)
    except ValueError as e:
        logger.warning(f"Page photo scan failed: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error scanning page image: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal error processing page image")


@router.post("/from-image-upload", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
async def create_book_from_image_upload(
    file: UploadFile = File(...),
    language: str = Form("fi"),
    translation_language: str = Form("en"),
    mode: str = Form("exact"),
    difficulty: str = Form("A2"),
    custom_title: Optional[str] = Form(None),
    model_tier: str = Form("cheap"),
    user_id: str = Form("guest"),
):
    """Multipart file upload variant of /from-image for direct file uploads and Swagger testing."""
    try:
        raw_bytes = await file.read()
        if not raw_bytes:
            raise ValueError("Uploaded image file is empty.")
        b64 = base64.b64encode(raw_bytes).decode("ascii")
        req = BookFromImageRequest(
            image_base64=b64,
            mime_type=file.content_type or "image/jpeg",
            language=language,
            translation_language=translation_language,
            mode=mode,
            difficulty=difficulty,
            custom_title=custom_title,
            model_tier=model_tier,
            user_id=user_id,
        )
        return await book_service.create_book_from_image(req)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in multipart image scan: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal error processing uploaded image")


@router.post("/enhance-text", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
async def enhance_imported_text(
    request: BookEnhanceTextRequest,
    x_gemini_api_key: Optional[str] = Header(None),
):
    """Clean, simplify, or translate imported text files / clipboard text and extract a glossary."""
    try:
        return await book_service.enhance_imported_text(request, api_key_override=x_gemini_api_key)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error enhancing imported text: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal error enhancing text")


@router.get("/{book_id}", response_model=BookInfoResponse, status_code=status.HTTP_200_OK)
async def get_book(book_id: str):
    """Retrieve generated or scanned book by ID."""
    try:
        return await book_service.get_book(book_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error fetching book: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal error fetching book")
