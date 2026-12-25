"""
Book service module.
Handles:
1) AI story/book generation (Gemini 4 & Flash-Lite)
2) Multimodal Photo/Camera Page -> Interactive Reading Material OCR & Adaptation
3) Imported File / Clipboard Text AI Cleaning, Simplification, Translation & Glossary Extraction
4) Supabase persistence with transparent in-memory fallback when DB is paused
"""

import logging
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID, uuid4

from app.database.connection import db
from app.models.book import (
    BookEnhanceTextRequest,
    BookFromImageRequest,
    BookGenerationRequest,
    BookInDB,
    BookInfoResponse,
    BookResponse,
    VocabPair,
)
from app.repositories.book_repository import BookRepository
from app.services.gemini_service import GeminiService

logger = logging.getLogger(__name__)


class BookService:
    """Service for AI-generated, Photo-scanned, and AI-enhanced reading material."""

    _memory_books: Dict[str, Tuple[BookInDB, str, List[VocabPair]]] = {}

    def __init__(self) -> None:
        self._book_repo: Optional[BookRepository] = None
        self.gemini_service = GeminiService()

    @property
    def book_repo(self) -> Optional[BookRepository]:
        if not db.is_available():
            return None
        if self._book_repo is None:
            try:
                self._book_repo = BookRepository()
            except Exception as e:
                logger.warning(f"BookRepository unavailable: {e}")
                db.mark_unavailable()
                return None
        return self._book_repo

    @staticmethod
    def _extract_vocab_pairs(raw_vocab: Any) -> List[VocabPair]:
        pairs: List[VocabPair] = []
        if isinstance(raw_vocab, list):
            for item in raw_vocab:
                if isinstance(item, dict):
                    w = str(item.get("word") or item.get("fi") or item.get("source") or "").strip()
                    t = str(item.get("translation") or item.get("en") or item.get("meaning") or "").strip()
                    if w and t:
                        pairs.append(VocabPair(word=w, translation=t))
        elif isinstance(raw_vocab, dict):
            for k, v in raw_vocab.items():
                if k and v:
                    pairs.append(VocabPair(word=str(k).strip(), translation=str(v).strip()))
        return pairs[:35]

    @staticmethod
    def _normalize_content(raw_content: Any) -> str:
        if isinstance(raw_content, list):
            chunks = []
            for item in raw_content:
                if isinstance(item, dict):
                    chunks.append(str(item.get("text") or item.get("paragraph") or "").strip())
                else:
                    chunks.append(str(item).strip())
            text = "\n\n".join(c for c in chunks if c)
        else:
            text = str(raw_content or "").strip()

        # Normalize excessive blank lines while keeping clean paragraph breaks
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    async def _persist_book(
        self,
        user_id: str,
        language: str,
        title: str,
        content: str,
        difficulty: Optional[str],
        topic: Optional[str],
        style: Optional[str],
        model_used: str,
        vocab: List[VocabPair],
    ) -> BookInDB:
        book_db = BookInDB(
            id=uuid4(),
            user_id=user_id or "guest",
            language=(language or "fi").lower(),
            title=title.strip()[:200],
            content=content,
            difficulty=difficulty,
            topic=topic,
            style=style,
            created_at=datetime.utcnow(),
        )
        # Always store in memory cache first so immediate reads succeed
        BookService._memory_books[str(book_db.id)] = (book_db, model_used, vocab)

        repo = self.book_repo
        if repo is not None:
            try:
                await repo.create_book(book_db)
            except Exception as e:
                logger.warning(f"Could not persist book to Supabase (kept in memory & client): {e}")
                db.mark_unavailable()

        return book_db

    # ------------------------------------------------------------------
    # 1. AI Story / Book Generator
    # ------------------------------------------------------------------
    async def generate_book(self, req: BookGenerationRequest, api_key_override: Optional[str] = None) -> BookResponse:
        lang_code = (req.language or "fi").lower()
        lang_name = GeminiService.LANGUAGE_NAMES.get(lang_code, lang_code.upper())
        word_limit = max(80, min(req.word_count or 260, 750))
        diff = req.difficulty or "A2"

        prompt = (
            f"Write an engaging short reading text in {lang_name} for a language learner.\n"
            f"- Target CEFR level: {diff}\n"
            f"- Target length: approximately {word_limit} words (3 to 5 clear paragraphs separated by \\n\\n)\n"
        )
        if req.topic:
            prompt += f"- Topic: {req.topic}\n"
        if req.style:
            prompt += f"- Genre / Style: {req.style}\n"
        if req.additional_prompt:
            prompt += f"- Extra instructions: {req.additional_prompt.strip()}\n"

        prompt += (
            "\nReturn ONLY a JSON object with these exact keys:\n"
            '{\n'
            '  "title": "Engaging title in target language",\n'
            '  "summary": "1-sentence English overview of the story",\n'
            '  "content": "Full story text with paragraphs separated by \\n\\n (plain text, NO HTML tags)",\n'
            '  "vocabulary": [{"word": "lowercase_word_from_text", "translation": "concise English meaning"}] // 15-22 key words from the story\n'
            '}'
        )

        gemini_client = GeminiService(api_key_override) if api_key_override else self.gemini_service
        raw_text, model_used = await gemini_client.generate_text_with_meta(
            prompt=prompt,
            model_tier=req.model_tier or "cheap",
            json_mode=True,
            temperature=0.65,
            max_output_tokens=2600,
        )

        parsed = self.gemini_service.parse_json_object(raw_text)
        if parsed:
            title = str(parsed.get("title") or req.topic or "Uusi tarina").strip()
            content = self._normalize_content(parsed.get("content"))
            summary = str(parsed.get("summary") or "").strip()
            vocab = self._extract_vocab_pairs(parsed.get("vocabulary"))
        else:
            lines = [ln.strip() for ln in raw_text.strip().splitlines() if ln.strip()]
            title = lines[0].strip("#* \"'") if lines else (req.topic or "Uusi tarina")
            content = "\n\n".join(lines[1:]) if len(lines) > 1 else raw_text.strip()
            summary = ""
            vocab = []

        if not content:
            raise ValueError("Gemini returned empty story content.")

        book_db = await self._persist_book(
            user_id=req.user_id,
            language=lang_code,
            title=title,
            content=content,
            difficulty=diff,
            topic=req.topic,
            style=req.style,
            model_used=model_used,
            vocab=vocab,
        )

        return BookResponse(
            success=True,
            book_id=str(book_db.id),
            title=book_db.title,
            content=book_db.content,
            summary=summary,
            model_used=model_used,
            source_type="ai_generated",
            vocabulary=vocab,
        )

    # ------------------------------------------------------------------
    # 2. Photo / Camera Page -> Interactive Reading Material (OCR + AI)
    # ------------------------------------------------------------------
    async def create_book_from_image(self, req: BookFromImageRequest, api_key_override: Optional[str] = None) -> BookResponse:
        lang_code = (req.language or "fi").lower()
        target_lang_name = GeminiService.LANGUAGE_NAMES.get(lang_code, lang_code.upper())
        gloss_lang_name = GeminiService.LANGUAGE_NAMES.get((req.translation_language or "en").lower(), "English")
        mode = (req.mode or "exact").strip().lower()
        diff = req.difficulty or "A2"

        if mode == "simplify":
            mode_instruction = (
                f"1. Read all visible text on the photographed page.\n"
                f"2. Rewrite and adapt the page into clear, learner-friendly {target_lang_name} at CEFR {diff} level, "
                f"preserving all key facts/dialogue and organizing into clean paragraphs (\\n\\n)."
            )
        elif mode in ("translate", "translate_to_target"):
            mode_instruction = (
                f"1. Read all visible text on the photographed page (whatever language it is in).\n"
                f"2. Translate and adapt it into natural, engaging {target_lang_name} suitable for CEFR {diff} learners, "
                f"organized into clean paragraphs (\\n\\n)."
            )
        else:
            mode_instruction = (
                f"1. Accurately transcribe all reading text visible in this photographed page/image.\n"
                f"2. Fix broken end-of-line word hyphenations (e.g., 'suomen-\\nkieli' -> 'suomenkieli'), "
                f"ignore stray page numbers or running headers, and preserve clean paragraph breaks (\\n\\n)."
            )

        extra = f"\nAdditional user note: {req.additional_prompt.strip()}" if req.additional_prompt else ""

        prompt = (
            f"You are an expert language-learning book digitizer.\n"
            f"{mode_instruction}{extra}\n\n"
            f"Also extract 15-25 important vocabulary words appearing in the resulting text with concise {gloss_lang_name} meanings.\n"
            "If the image contains no readable text at all, describe the scene in 2 short paragraphs in "
            f"{target_lang_name} (CEFR {diff}) so the learner can still practice reading about what they photographed!\n\n"
            "Return ONLY valid JSON with these exact keys:\n"
            "{\n"
            '  "title": "Detected heading or concise descriptive title",\n'
            f'  "summary": "1-sentence {gloss_lang_name} summary of this page",\n'
            '  "content": "Clean reading paragraphs separated by \\n\\n",\n'
            f'  "vocabulary": [{{"word": "word_in_text", "translation": "{gloss_lang_name} meaning"}}]\n'
            "}"
        )

        gemini_client = GeminiService(api_key_override) if api_key_override else self.gemini_service
        raw_text, model_used = await gemini_client.generate_multimodal_with_meta(
            prompt=prompt,
            image_base64=req.image_base64,
            mime_type=req.mime_type or "image/jpeg",
            model_tier=req.model_tier or "cheap",
            json_mode=True,
            temperature=0.2,
            max_output_tokens=3200,
        )

        parsed = self.gemini_service.parse_json_object(raw_text)
        if parsed:
            detected_title = str(parsed.get("title") or "Scanned Page").strip()
            content = self._normalize_content(parsed.get("content"))
            summary = str(parsed.get("summary") or "Digitized from page photo").strip()
            vocab = self._extract_vocab_pairs(parsed.get("vocabulary"))
        else:
            detected_title = "Scanned Page"
            content = self._normalize_content(raw_text)
            summary = "Digitized from page photo"
            vocab = []

        final_title = (req.custom_title or "").strip() or detected_title
        if not content:
            raise ValueError("Could not extract readable text from the image.")

        book_db = await self._persist_book(
            user_id=req.user_id or "guest",
            language=lang_code,
            title=final_title,
            content=content,
            difficulty=diff,
            topic=f"photo_scan:{mode}",
            style="scanned_page",
            model_used=model_used,
            vocab=vocab,
        )

        return BookResponse(
            success=True,
            book_id=str(book_db.id),
            title=book_db.title,
            content=book_db.content,
            summary=summary,
            model_used=model_used,
            source_type="photo_scan",
            vocabulary=vocab,
        )

    # ------------------------------------------------------------------
    # 3. Imported File / Clipboard Text Enhancer + Glossary Extractor
    # ------------------------------------------------------------------
    async def enhance_imported_text(self, req: BookEnhanceTextRequest, api_key_override: Optional[str] = None) -> BookResponse:
        lang_code = (req.language or "fi").lower()
        target_lang_name = GeminiService.LANGUAGE_NAMES.get(lang_code, lang_code.upper())
        gloss_lang_name = GeminiService.LANGUAGE_NAMES.get((req.translation_language or "en").lower(), "English")
        mode = (req.mode or "clean").strip().lower()
        diff = req.difficulty or "A2"

        clipped_input = req.raw_text.strip()[:12000]

        if mode == "simplify":
            task_desc = (
                f"Adapt and simplify the imported text into clear {target_lang_name} at CEFR {diff} level "
                "with clean paragraph breaks (\\n\\n)."
            )
        elif mode in ("translate", "translate_to_target"):
            task_desc = (
                f"Translate and adapt the imported text into natural {target_lang_name} (CEFR {diff}) "
                "with clean paragraph breaks (\\n\\n)."
            )
        else:
            task_desc = (
                "Clean up formatting artifacts (subtitle timestamps, broken line wraps, stray markup) while keeping "
                "the original wording intact and organizing into readable paragraphs (\\n\\n)."
            )

        prompt = (
            f"You are preparing imported reading material for a {target_lang_name} learner.\n"
            f"Task: {task_desc}\n"
            f"Also extract 20 useful vocabulary words from the text with concise {gloss_lang_name} meanings.\n\n"
            f"--- IMPORTED TEXT START ---\n{clipped_input}\n--- IMPORTED TEXT END ---\n\n"
            "Return ONLY valid JSON with keys:\n"
            '{"title": "...", "summary": "...", "content": "...", "vocabulary": [{"word": "...", "translation": "..."}]}'
        )

        gemini_client = GeminiService(api_key_override) if api_key_override else self.gemini_service
        raw_text, model_used = await gemini_client.generate_text_with_meta(
            prompt=prompt,
            model_tier=req.model_tier or "cheap",
            json_mode=True,
            temperature=0.25,
            max_output_tokens=3200,
        )

        parsed = self.gemini_service.parse_json_object(raw_text)
        if parsed:
            detected_title = str(parsed.get("title") or "Imported Reading").strip()
            content = self._normalize_content(parsed.get("content")) or self._normalize_content(clipped_input)
            summary = str(parsed.get("summary") or "Enhanced imported reading").strip()
            vocab = self._extract_vocab_pairs(parsed.get("vocabulary"))
        else:
            detected_title = "Imported Reading"
            content = self._normalize_content(clipped_input)
            summary = "Imported text"
            vocab = []

        final_title = (req.custom_title or "").strip() or detected_title

        book_db = await self._persist_book(
            user_id=req.user_id or "guest",
            language=lang_code,
            title=final_title,
            content=content,
            difficulty=diff,
            topic=f"file_import:{mode}",
            style="imported_text",
            model_used=model_used,
            vocab=vocab,
        )

        return BookResponse(
            success=True,
            book_id=str(book_db.id),
            title=book_db.title,
            content=book_db.content,
            summary=summary,
            model_used=model_used,
            source_type="file_import",
            vocabulary=vocab,
        )

    # ------------------------------------------------------------------
    # 4. Fetch Book by ID (Memory + Supabase)
    # ------------------------------------------------------------------
    async def get_book(self, book_id: str) -> BookInfoResponse:
        if book_id in BookService._memory_books:
            b, model_used, vocab = BookService._memory_books[book_id]
            return BookInfoResponse(
                book_id=str(b.id),
                language=b.language,
                title=b.title,
                content=b.content,
                difficulty=b.difficulty,
                topic=b.topic,
                style=b.style,
                created_at=b.created_at,
                model_used=model_used,
                vocabulary=vocab,
            )

        repo = self.book_repo
        if repo is not None:
            try:
                book = await repo.get_book_by_id(book_id)
                if book:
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
            except Exception as e:
                logger.warning(f"Supabase get_book failed: {e}")
                db.mark_unavailable()

        raise ValueError("Book not found")
