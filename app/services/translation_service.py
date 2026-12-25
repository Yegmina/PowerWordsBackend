"""
Translation service module.
Combines fast in-memory LRU cache, Supabase lookup (when connected),
and ultra-cheap Gemini Flash-Lite single & batch translation.
"""

from collections import OrderedDict
import logging
from typing import Dict, List, Optional, Tuple
import httpx

from app.database.connection import db
from app.models.translation import (
    BatchTranslationItem,
    BatchTranslationRequest,
    BatchTranslationResult,
    TranslationEntry,
    TranslationPriority,
    TranslationRequest,
    TranslationResult,
)
from app.repositories.translation_repository import TranslationRepository
from app.services.gemini_service import GeminiService

logger = logging.getLogger(__name__)


class TranslationService:
    """Service for handling single-word and batch translation operations."""

    _memory_cache: "OrderedDict[Tuple[str, str, str], str]" = OrderedDict()
    _MAX_CACHE_SIZE: int = 4000

    def __init__(self) -> None:
        self._translation_repo: Optional[TranslationRepository] = None
        self.gemini_service = GeminiService()

    @property
    def translation_repo(self) -> Optional[TranslationRepository]:
        if not db.is_available():
            return None
        if self._translation_repo is None:
            try:
                self._translation_repo = TranslationRepository()
            except Exception as e:
                logger.warning(f"TranslationRepository unavailable: {e}")
                db.mark_unavailable()
                return None
        return self._translation_repo

    @classmethod
    def _cache_get(cls, src: str, tgt: str, word: str) -> Optional[str]:
        key = (src.lower(), tgt.lower(), word.strip().lower())
        val = cls._memory_cache.get(key)
        if val is not None:
            cls._memory_cache.move_to_end(key)
        return val

    @classmethod
    def _cache_put(cls, src: str, tgt: str, word: str, translation: str) -> None:
        if not word or not translation:
            return
        key = (src.lower(), tgt.lower(), word.strip().lower())
        cls._memory_cache[key] = translation
        cls._memory_cache.move_to_end(key)
        while len(cls._memory_cache) > cls._MAX_CACHE_SIZE:
            cls._memory_cache.popitem(last=False)

    async def translate(self, request: TranslationRequest, api_key_override: Optional[str] = None) -> TranslationResult:
        src = request.original_language.lower().strip()
        tgt = request.translated_language.lower().strip()
        word = request.word.strip()

        # 1. Fast memory cache check (when no custom context overrides)
        if not request.context:
            cached = self._cache_get(src, tgt, word)
            if cached:
                return TranslationResult(
                    success=True,
                    translations=[cached],
                    source_word=word,
                    source_language=src,
                    target_language=tgt,
                    message="Cached translation",
                )

        # 2. Supabase DB lookup if database is connected
        repo = self.translation_repo
        if repo is not None:
            try:
                await repo.ensure_translation_table(src, tgt)
                translations = await repo.find_translations(
                    source_lang=src,
                    target_lang=tgt,
                    word=word,
                    context=request.context,
                )
                if translations:
                    prioritized = await self._prioritize_translations(translations, request.context)
                    for trans in prioritized[:2]:
                        await repo.increment_usage_count(src, tgt, str(trans.id))
                    best_words = [t.target_word for t in prioritized[:2]]
                    if best_words:
                        self._cache_put(src, tgt, word, best_words[0])
                        return TranslationResult(
                            success=True,
                            translations=best_words,
                            source_word=word,
                            source_language=src,
                            target_language=tgt,
                        )
            except Exception as e:
                logger.warning(f"Supabase translation lookup skipped (using Gemini directly): {e}")
                db.mark_unavailable()

        # 3. Gemini Flash-Lite translation
        gemini_client = GeminiService(api_key_override) if api_key_override else self.gemini_service
        gemini_translation = await gemini_client.translate_word(
            word=word,
            source_language=src,
            target_language=tgt,
            context=request.context,
        )

        # 3b. Resilient fallback dictionary lookup if Gemini quota/credits are depleted
        if not gemini_translation:
            gemini_translation = await self._fallback_public_translate(word, src, tgt)

        if gemini_translation:
            self._cache_put(src, tgt, word, gemini_translation)
            if repo is not None and db.is_available():
                try:
                    saved = await repo.add_translation(
                        source_lang=src,
                        target_lang=tgt,
                        source_word=word,
                        target_word=gemini_translation,
                        created_by=request.user_id,
                        context=request.context,
                        is_verified=False,
                    )
                    if saved:
                        await repo.increment_usage_count(src, tgt, str(saved.id))
                except Exception as e:
                    logger.warning(f"Could not persist translation to Supabase: {e}")

            return TranslationResult(
                success=True,
                translations=[gemini_translation],
                source_word=word,
                source_language=src,
                target_language=tgt,
                message="Translation generated by AI",
            )

        return TranslationResult(
            success=False,
            translations=[],
            source_word=word,
            source_language=src,
            target_language=tgt,
            message="Failed to generate translation",
        )

    async def translate_batch(self, request: BatchTranslationRequest, api_key_override: Optional[str] = None) -> BatchTranslationResult:
        src = request.original_language.lower().strip()
        tgt = request.translated_language.lower().strip()

        items: List[BatchTranslationItem] = []
        missing: List[str] = []

        for w in request.words:
            cw = (w or "").strip()
            if not cw:
                continue
            cached = self._cache_get(src, tgt, cw)
            if cached:
                items.append(BatchTranslationItem(word=cw, translation=cached))
            else:
                missing.append(cw)

        model_used = "cache"
        if missing:
            gemini_client = GeminiService(api_key_override) if api_key_override else self.gemini_service
            batch_map, model_used = await gemini_client.translate_batch(
                words=missing,
                source_language=src,
                target_language=tgt,
                context=request.context,
            )
            for k, v in batch_map.items():
                self._cache_put(src, tgt, k, v)
                items.append(BatchTranslationItem(word=k, translation=v))

        return BatchTranslationResult(
            success=len(items) > 0,
            source_language=src,
            target_language=tgt,
            model_used=model_used,
            items=items,
        )

    @staticmethod
    async def _fallback_public_translate(word: str, src: str, tgt: str) -> Optional[str]:
        """Lightweight public translation fallback when Gemini API credits/quota are temporarily exhausted."""
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    "https://api.mymemory.translated.net/get",
                    params={"q": word, "langpair": f"{src}|{tgt}"},
                    timeout=8.0,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    txt = str(data.get("responseData", {}).get("translatedText") or "").strip()
                    if txt and "MYMEMORY WARNING" not in txt.upper():
                        return txt
        except Exception as e:
            logger.warning(f"Fallback translation skipped: {e}")
        return None

    async def _prioritize_translations(
        self,
        translations: List[TranslationEntry],
        user_context: Optional[str] = None,
    ) -> List[TranslationEntry]:
        if not translations:
            return []
        scored = []
        for trans in translations:
            exact = False
            if user_context and trans.context:
                exact = user_context.lower().strip() == trans.context.lower().strip()
            score = TranslationPriority.calculate_priority(trans, user_context, exact)
            scored.append((score, trans))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [t for _, t in scored]

    async def add_verified_translation(
        self,
        source_lang: str,
        target_lang: str,
        source_word: str,
        target_word: str,
        created_by: str,
        context: Optional[str] = None,
        priority: int = 100,
    ) -> bool:
        self._cache_put(source_lang, target_lang, source_word, target_word)
        repo = self.translation_repo
        if repo is None:
            return True
        try:
            exists = await repo.check_translation_exists(source_lang, target_lang, source_word, target_word)
            if exists:
                return False
            res = await repo.add_translation(
                source_lang=source_lang,
                target_lang=target_lang,
                source_word=source_word,
                target_word=target_word,
                created_by=created_by,
                context=context,
                is_verified=True,
            )
            return res is not None
        except Exception as e:
            logger.error(f"Error adding verified translation: {e}")
            return False
