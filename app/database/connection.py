"""
Database connection module.
Manages Supabase client initialization with fast circuit-breaker fallback
so Gemini translation, login, and book generation remain 100% operational
even when a free-tier Supabase instance is paused or unreachable.
"""

import logging
import time
from typing import Optional
from app.core.config import settings

try:
    from supabase import Client, create_client
except Exception:  # pragma: no cover
    Client = object  # type: ignore
    create_client = None  # type: ignore

logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Manages the Supabase database connection with cached availability state."""

    _instance: Optional["DatabaseConnection"] = None
    _client: Optional[Client] = None
    _last_check_ts: float = 0.0
    _is_healthy: bool = False
    _FAILURE_COOLDOWN_SEC: float = 30.0
    _SUCCESS_TTL_SEC: float = 60.0

    def __new__(cls) -> "DatabaseConnection":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        if self._client is None and settings.supabase_url and settings.supabase_key:
            self._initialize_client()

    def _initialize_client(self) -> None:
        if not settings.supabase_url or not settings.supabase_key or create_client is None:
            self._client = None
            self._is_healthy = False
            return
        try:
            self._client = create_client(
                supabase_url=settings.supabase_url,
                supabase_key=settings.supabase_key,
            )
            logger.info("Supabase client initialized")
        except Exception as e:
            logger.warning(f"Could not initialize Supabase client (using memory fallback): {e}")
            self._client = None
            self._is_healthy = False

    @property
    def client(self) -> Optional[Client]:
        if self._client is None and settings.supabase_url and settings.supabase_key:
            self._initialize_client()
        return self._client

    def is_available(self) -> bool:
        """Fast cached check so paused Supabase never adds multi-second latency per request."""
        now = time.monotonic()
        ttl = self._SUCCESS_TTL_SEC if self._is_healthy else self._FAILURE_COOLDOWN_SEC
        if self._last_check_ts > 0 and (now - self._last_check_ts) < ttl:
            return self._is_healthy
        return self.health_check()

    def mark_unavailable(self) -> None:
        """Trip circuit breaker for 30s when a DB query raises a connection error."""
        self._is_healthy = False
        self._last_check_ts = time.monotonic()

    def health_check(self) -> bool:
        self._last_check_ts = time.monotonic()
        if self.client is None:
            self._is_healthy = False
            return False
        try:
            self.client.table("users").select("id").limit(1).execute()
            self._is_healthy = True
            return True
        except Exception as e:
            logger.warning(f"Supabase health check unavailable (memory fallback active): {e}")
            self._is_healthy = False
            return False


db = DatabaseConnection()
