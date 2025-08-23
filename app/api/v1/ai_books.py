"""
AI Books API routes.
"""

import logging
from fastapi import APIRouter, HTTPException, status

from app.models.book import BookGenerationRequest, BookResponse, BookInfoResponse
from app.services.book_service import BookService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ai-books", tags=["AI Books"])

book_service = BookService()


@router.post("/generate", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
async def generate_book(request: BookGenerationRequest):
    """Generate a new AI-powered short book."""
    try:
        result = await book_service.generate_book(request)
        return result
    except ValueError as e:
        logger.warning(f"Book generation failed: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error generating book: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal error generating book")


@router.get("/{book_id}", response_model=BookInfoResponse, status_code=status.HTTP_200_OK)
async def get_book(book_id: str):
    """Retrieve generated book by ID."""
    try:
        info = await book_service.get_book(book_id)
        return info
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error fetching book: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal error fetching book")
