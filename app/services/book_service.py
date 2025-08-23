"""
Book service module.
Handles generation of AI books using Gemini and DB persistence.
"""

import logging
from typing import Optional
import json

from app.models.book import (
    BookGenerationRequest,
    BookResponse,
    BookInDB,
    BookInfoResponse,
)
from app.repositories.book_repository import BookRepository
from app.repositories.user_repository import UserRepository
from app.services.gemini_service import GeminiService

logger = logging.getLogger(__name__)


class BookService:
    """Service for AI-generated books."""

    def __init__(self):
        self.book_repo = BookRepository()
        self.user_repo = UserRepository()
        self.gemini_service = GeminiService()

    async def _validate_user(self, user_id: str):
        user = await self.user_repo.get_user_by_id(user_id)
        if not user:
            raise ValueError("Invalid user_id – user not found")
        return user

    def _build_prompt(self, req: BookGenerationRequest) -> str:
        """Construct a concise prompt for Gemini based on request fields."""
        base_prompt = f"Write a short book in {req.language.upper()} suitable for language learners."
        if req.difficulty:
            base_prompt += f" Difficulty level: {req.difficulty}."
        if req.topic:
            base_prompt += f" Topic: {req.topic}."
        if req.style:
            base_prompt += f" Style: {req.style}."
        if req.additional_prompt:
            base_prompt += " " + req.additional_prompt.strip()
        # Output requirement so parsing is easy
        base_prompt += (
            " Return ONLY raw JSON (no markdown or code fences) with keys 'title' and 'content'. "
            "Limit content to maximum 300 words."
        )
        return base_prompt

    def _parse_gemini_response(self, text: str) -> Optional[tuple]:
        """Extract title and content from Gemini raw response."""
        import re

        # Remove markdown code fences if present
        fence_pattern = r"```[a-zA-Z]*\s*([\s\S]*?)\s*```"
        m = re.search(fence_pattern, text)
        if m:
            text = m.group(1).strip()

        # Try direct JSON
        try:
            data = json.loads(text)
            return data.get("title"), data.get("content")
        except Exception:
            pass
        # Fallback: simple regex split first line as title
        parts = text.strip().split("\n", 1)
        if len(parts) == 2:
            return parts[0].strip().strip('"'), parts[1].strip()
        return None

    async def generate_book(self, req: BookGenerationRequest) -> BookResponse:
        """Generate a book using Gemini and save to DB."""
        # 1. validate user
        await self._validate_user(req.user_id)

        # 2. build prompt
        prompt = self._build_prompt(req)
        logger.info(f"Generated prompt for Gemini: {prompt[:200]}…")

        # 3. call Gemini content generation
        try:
            gemini_text = await self.gemini_service.generate_content(prompt)
        except Exception as e:
            logger.error(f"Gemini call failed: {e}")
            raise

        parsed = self._parse_gemini_response(gemini_text)
        if not parsed:
            raise ValueError("Failed to parse Gemini response")
        title, content = parsed
        # Handle Gemini returning arrays instead of strings
        if isinstance(content, list):
            content = " ".join(str(x) for x in content)
        if isinstance(title, list):
            title = " ".join(str(x) for x in title)

        if not title or not content:
            raise ValueError("Gemini response missing title/content")

        # Trim content to ~300 words just in case
        words = content.split()
        if len(words) > 300:
            content = " ".join(words[:300])

        # 4. save to DB
        book_db = BookInDB(
            user_id=req.user_id,
            language=req.language,
            title=title,
            content=content,
            difficulty=req.difficulty,
            topic=req.topic,
            style=req.style,
        )
        await self.book_repo.create_book(book_db)

        return BookResponse(success=True, book_id=str(book_db.id), title=title, content=content)

    async def get_book(self, book_id: str) -> BookInfoResponse:
        book = await self.book_repo.get_book_by_id(book_id)
        if not book:
            raise ValueError("Book not found")
        return BookInfoResponse(
            book_id=str(book.id),
            language=book.language,
            title=book.title,
            content=book.content,
            difficulty=book.difficulty,
            topic=book.topic,
            style=book.style,
            created_at=book.created_at,
        )
