"""
Gemini API service for AI-powered translations, story generation, and Photo/Page OCR.
Supports Gemini 4 (e.g. gemini-4-hydrogen) and ultra-cheap Flash-Lite models
(gemini-3.5-flash-lite, gemini-3.1-flash-lite, gemini-2.5-flash-lite)
with live /v1beta/models discovery and automatic per-request failover.
"""

import base64
import json
import logging
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


class GeminiService:
    """Multimodal Gemini client with smart cost/quality model tiering and failover."""

    API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"

    # Ordered fallback chains if /v1beta/models discovery hasn't run or as priority anchors
    CHEAP_FALLBACK_CHAIN = [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash-lite",
        "gemini-3.5-flash",
        "gemini-2.5-flash",
    ]

    GEMINI4_FALLBACK_CHAIN = [
        "gemini-4-hydrogen",
        "gemini-4-helium",
        "gemini-4-neon",
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash-lite",
    ]

    _discovered_models: List[str] = []
    _discovery_ts: float = 0.0
    _DISCOVERY_TTL_SEC: float = 3600.0
    _preferred_working_by_tier: Dict[str, str] = {}
    _temporarily_blocked: Dict[str, float] = {}

    LANGUAGE_NAMES = {
        "fi": "Finnish",
        "en": "English",
        "sv": "Swedish",
        "de": "German",
        "fr": "French",
        "es": "Spanish",
        "ru": "Russian",
        "uk": "Ukrainian",
        "ja": "Japanese",
        "zh": "Chinese",
        "ko": "Korean",
    }

    def __init__(self, api_key_override: Optional[str] = None) -> None:
        self.api_key = (api_key_override or "").strip() or settings.gemini_api_key
        if not self.api_key:
            logger.warning("GEMINI_API_KEY not configured")

    # ------------------------------------------------------------------
    # Model Discovery & Candidate Selection
    # ------------------------------------------------------------------
    async def discover_available_models(self, force: bool = False) -> List[str]:
        """Fetch generateContent-capable models from Google AI Studio (cached 1h)."""
        if not self.api_key:
            return []
        now = time.monotonic()
        if not force and GeminiService._discovered_models and (now - GeminiService._discovery_ts) < self._DISCOVERY_TTL_SEC:
            return GeminiService._discovered_models

        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    self.API_ROOT,
                    params={"key": self.api_key, "pageSize": 100},
                    timeout=10.0,
                )
                if resp.status_code == 200:
                    payload = resp.json()
                    models: List[str] = []
                    for item in payload.get("models", []):
                        methods = item.get("supportedGenerationMethods", []) or []
                        if "generateContent" not in methods:
                            continue
                        raw_name = item.get("name", "")
                        short = raw_name.replace("models/", "").strip()
                        # Skip specialized audio-only / embedding / image-gen-only endpoints
                        lowered = short.lower()
                        if any(skip in lowered for skip in ("tts", "embedding", "imagen", "veo", "aqa", "audio", "robotics", "computer-use", "-image")):
                            continue
                        if short.startswith("gemini-"):
                            models.append(short)
                    if models:
                        GeminiService._discovered_models = models
                        GeminiService._discovery_ts = now
                        logger.info(f"Discovered {len(models)} generateContent Gemini models")
        except Exception as e:
            logger.warning(f"Model discovery skipped (using static chain): {e}")

        return GeminiService._discovered_models

    async def get_candidate_chain(self, model_tier: Optional[str] = "cheap") -> List[str]:
        """Build ordered list of model IDs for 'cheap' (Flash-Lite) or 'gemini4' (Quality) tier."""
        tier = (model_tier or "cheap").strip().lower()
        is_gemini4 = tier in ("gemini4", "gemini-4", "quality", "pro", "smart")

        discovered = await self.discover_available_models()
        discovered_set = set(discovered)

        candidates: List[str] = []

        def add_unique(m: Optional[str]) -> None:
            if m and m not in candidates:
                candidates.append(m)

        # Remembered working model for this tier goes first unless blocked
        remembered = GeminiService._preferred_working_by_tier.get("gemini4" if is_gemini4 else "cheap")
        now = time.monotonic()
        if remembered and GeminiService._temporarily_blocked.get(remembered, 0.0) <= now:
            add_unique(remembered)

        if is_gemini4:
            add_unique(settings.gemini_quality_model)
            # Add any discovered gemini-4* models first!
            for m in sorted(discovered, reverse=True):
                if m.startswith("gemini-4"):
                    add_unique(m)
            for m in self.GEMINI4_FALLBACK_CHAIN:
                if not discovered_set or m in discovered_set or m.startswith("gemini-"):
                    add_unique(m)
            for m in sorted(discovered, reverse=True):
                if "flash" in m:
                    add_unique(m)
        else:
            add_unique(settings.gemini_default_model)
            # Prefer newest discovered flash-lite models first
            for m in sorted(discovered, reverse=True):
                if "flash-lite" in m and "2.0" not in m and "1.5" not in m:
                    add_unique(m)
            for m in self.CHEAP_FALLBACK_CHAIN:
                if not discovered_set or m in discovered_set or m.startswith("gemini-"):
                    add_unique(m)
            for m in sorted(discovered, reverse=True):
                if "flash" in m and "2.0" not in m:
                    add_unique(m)

        # Filter out models blocked in the last 120 seconds (unless all are blocked)
        unblocked = [m for m in candidates if GeminiService._temporarily_blocked.get(m, 0.0) <= now]
        return unblocked if unblocked else candidates

    # ------------------------------------------------------------------
    # Core Request Executor with Failover
    # ------------------------------------------------------------------
    async def _call_gemini_with_failover(
        self,
        parts: List[Dict[str, Any]],
        model_tier: Optional[str] = "cheap",
        json_mode: bool = False,
        temperature: float = 0.3,
        max_output_tokens: int = 2048,
        timeout_sec: float = 55.0,
    ) -> Tuple[str, str]:
        """Execute generateContent across candidate models until one succeeds. Returns (text, model_used)."""
        if not self.api_key:
            raise ValueError("Gemini API key is not configured on the server.")

        tier_key = "gemini4" if (model_tier or "").lower() in ("gemini4", "gemini-4", "quality", "pro", "smart") else "cheap"
        chain = await self.get_candidate_chain(tier_key)

        gen_config: Dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens,
        }
        if json_mode:
            gen_config["responseMimeType"] = "application/json"

        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": gen_config,
        }

        last_error = "No candidate models available"
        async with httpx.AsyncClient() as client:
            for model_id in chain:
                url = f"{self.API_ROOT}/{model_id}:generateContent"
                try:
                    resp = await client.post(
                        url,
                        params={"key": self.api_key},
                        json=payload,
                        headers={"Content-Type": "application/json"},
                        timeout=timeout_sec,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        text = self._extract_text(data)
                        if text:
                            GeminiService._preferred_working_by_tier[tier_key] = model_id
                            return text, model_id
                        last_error = f"Empty candidates from {model_id}"
                    elif resp.status_code == 402:
                        # 402 = AI Studio project prepayment credits depleted; try remaining candidates in case a free-tier model is allowed, else surface clear billing message
                        last_error = (
                            f"Google AI Studio credits depleted (HTTP 402 on {model_id}). "
                            "Top up prepayment credits at aistudio.google.com or provide a fresh GEMINI_API_KEY."
                        )
                        logger.warning(f"Model {model_id} returned HTTP 402 (credits depleted), trying next...")
                        continue
                    elif resp.status_code in (400, 403, 404, 429, 500, 503):
                        # If json_mode caused a 400 on an older/preview model, retry once without responseMimeType
                        if resp.status_code == 400 and json_mode and "responseMimeType" in resp.text:
                            fallback_payload = {
                                "contents": [{"parts": parts}],
                                "generationConfig": {"temperature": temperature, "maxOutputTokens": max_output_tokens},
                            }
                            retry_resp = await client.post(
                                url,
                                params={"key": self.api_key},
                                json=fallback_payload,
                                headers={"Content-Type": "application/json"},
                                timeout=timeout_sec,
                            )
                            if retry_resp.status_code == 200:
                                text = self._extract_text(retry_resp.json())
                                if text:
                                    GeminiService._preferred_working_by_tier[tier_key] = model_id
                                    return text, model_id

                        # Block 403/404 models for 10 min, 429/503 for 60 sec, and move to next candidate
                        block_dur = 600.0 if resp.status_code in (403, 404) else 60.0
                        GeminiService._temporarily_blocked[model_id] = time.monotonic() + block_dur
                        last_error = f"{model_id} HTTP {resp.status_code}: {resp.text[:220]}"
                        logger.warning(f"Model {model_id} unavailable ({resp.status_code}), trying next fallback...")
                        continue
                    else:
                        last_error = f"{model_id} HTTP {resp.status_code}: {resp.text[:220]}"
                except Exception as e:
                    last_error = f"{model_id} error: {e}"
                    logger.warning(f"Error calling {model_id}: {e}, trying next fallback...")
                    continue

        raise ValueError(f"All Gemini candidate models failed. Last error: {last_error}")

    @staticmethod
    def _extract_text(api_response: Dict[str, Any]) -> Optional[str]:
        candidates = api_response.get("candidates") or []
        if not candidates:
            return None
        parts = candidates[0].get("content", {}).get("parts") or []
        chunks = [p.get("text", "") for p in parts if "text" in p and not p.get("thought", False)]
        if not chunks:
            chunks = [p.get("text", "") for p in parts if "text" in p]
        joined = "\n".join(c.strip() for c in chunks if c and c.strip()).strip()
        return joined if joined else None

    @staticmethod
    def parse_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
        """Robustly extract a JSON object even if wrapped in markdown fences or prose."""
        if not raw_text:
            return None
        cleaned = raw_text.strip()
        fence = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
        if fence:
            cleaned = fence.group(1).strip()
        try:
            obj = json.loads(cleaned)
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
        # Find outermost { ... }
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            try:
                obj = json.loads(cleaned[start : end + 1])
                if isinstance(obj, dict):
                    return obj
            except Exception:
                pass
        return None

    # ------------------------------------------------------------------
    # Public Generation & Multimodal Vision Methods
    # ------------------------------------------------------------------
    async def generate_content(self, prompt: str, model_tier: str = "cheap") -> str:
        text, _ = await self.generate_text_with_meta(prompt, model_tier=model_tier)
        return text

    async def generate_text_with_meta(
        self,
        prompt: str,
        model_tier: str = "cheap",
        json_mode: bool = False,
        temperature: float = 0.4,
        max_output_tokens: int = 2200,
    ) -> Tuple[str, str]:
        return await self._call_gemini_with_failover(
            parts=[{"text": prompt}],
            model_tier=model_tier,
            json_mode=json_mode,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )

    async def generate_multimodal_with_meta(
        self,
        prompt: str,
        image_base64: str,
        mime_type: str = "image/jpeg",
        model_tier: str = "cheap",
        json_mode: bool = True,
        temperature: float = 0.25,
        max_output_tokens: int = 3200,
    ) -> Tuple[str, str]:
        """Send an image (book page photo / screenshot) + prompt to Gemini Vision."""
        clean_b64 = (image_base64 or "").strip()
        if "," in clean_b64 and clean_b64.lower().startswith("data:"):
            header, clean_b64 = clean_b64.split(",", 1)
            m = re.search(r"data:([^;]+);base64", header, re.IGNORECASE)
            if m:
                mime_type = m.group(1).strip()

        # Remove whitespace/newlines and validate base64
        clean_b64 = re.sub(r"\s+", "", clean_b64)
        try:
            raw_bytes = base64.b64decode(clean_b64, validate=False)
            if len(raw_bytes) < 16:
                raise ValueError("Decoded image is too small.")
        except Exception as e:
            raise ValueError(f"Invalid base64 image payload: {e}")

        parts: List[Dict[str, Any]] = [
            {
                "inlineData": {
                    "mimeType": mime_type or "image/jpeg",
                    "data": clean_b64,
                }
            },
            {"text": prompt},
        ]
        return await self._call_gemini_with_failover(
            parts=parts,
            model_tier=model_tier,
            json_mode=json_mode,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            timeout_sec=65.0,
        )

    # ------------------------------------------------------------------
    # Single & Batch Word Translation (Ultra-Cheap Flash-Lite)
    # ------------------------------------------------------------------
    async def translate_word(
        self,
        word: str,
        source_language: str,
        target_language: str,
        context: Optional[str] = None,
    ) -> Optional[str]:
        if not self.api_key:
            return None
        source_name = self.LANGUAGE_NAMES.get(source_language.lower(), source_language.upper())
        target_name = self.LANGUAGE_NAMES.get(target_language.lower(), target_language.upper())

        prompt = f'Translate the word or phrase "{word}" from {source_name} to {target_name}.\n'
        if context:
            prompt += f'Context sentence: "{context}"\n'
        prompt += (
            "Respond with ONLY the concise translation (1-4 words max, base meaning + inflected hint if helpful, "
            "no quotes, no explanations)."
        )
        try:
            text, _ = await self._call_gemini_with_failover(
                parts=[{"text": prompt}],
                model_tier="cheap",
                json_mode=False,
                temperature=0.1,
                max_output_tokens=60,
                timeout_sec=25.0,
            )
            cleaned = text.strip().strip("\"'")
            if "\n" in cleaned:
                cleaned = cleaned.split("\n")[0].strip()
            return cleaned if cleaned else None
        except Exception as e:
            logger.error(f"translate_word error for '{word}': {e}")
            return None

    async def translate_batch(
        self,
        words: List[str],
        source_language: str,
        target_language: str,
        context: Optional[str] = None,
    ) -> Tuple[Dict[str, str], str]:
        """Translate up to 60 words in a single cheap Flash-Lite JSON call."""
        clean_words = []
        seen = set()
        for w in words:
            cw = (w or "").strip()
            if cw and cw.lower() not in seen:
                seen.add(cw.lower())
                clean_words.append(cw)
            if len(clean_words) >= 60:
                break

        if not clean_words:
            return {}, "none"

        source_name = self.LANGUAGE_NAMES.get(source_language.lower(), source_language.upper())
        target_name = self.LANGUAGE_NAMES.get(target_language.lower(), target_language.upper())
        words_json = json.dumps(clean_words, ensure_ascii=False)

        prompt = (
            f"Translate each {source_name} word in this JSON list into concise {target_name} meanings:\n"
            f"{words_json}\n"
        )
        if context:
            prompt += f"Context topic: {context[:300]}\n"
        prompt += (
            'Return ONLY valid JSON with key "items" containing objects {"word": "<original>", "translation": "<meaning>"}.'
        )

        raw_text, model_used = await self.generate_text_with_meta(
            prompt=prompt,
            model_tier="cheap",
            json_mode=True,
            temperature=0.1,
            max_output_tokens=2048,
        )
        parsed = self.parse_json_object(raw_text) or {}
        result_map: Dict[str, str] = {}
        items = parsed.get("items") or parsed.get("translations") or []
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict):
                    k = str(item.get("word", "")).strip()
                    v = str(item.get("translation", "")).strip()
                    if k and v:
                        result_map[k] = v
        elif isinstance(items, dict):
            for k, v in items.items():
                if k and v:
                    result_map[str(k).strip()] = str(v).strip()

        return result_map, model_used
