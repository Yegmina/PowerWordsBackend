"""
Authentication service module.
Uses Supabase when connected and transparently falls back to deterministic UUID5 sessions
when a free-tier Supabase project is paused, so players are never locked out of AI features.
"""

import logging
import secrets
import string
from typing import Dict, Optional
from uuid import NAMESPACE_DNS, uuid5

from app.database.connection import db
from app.models.user import LoginResponse
from app.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class AuthService:
    """Service for handling authentication operations with resilient session fallback."""

    _memory_users_by_login: Dict[str, str] = {}

    def __init__(self) -> None:
        self._user_repo: Optional[UserRepository] = None

    @property
    def user_repository(self) -> Optional[UserRepository]:
        if not db.is_available():
            return None
        if self._user_repo is None:
            try:
                self._user_repo = UserRepository()
            except Exception as e:
                logger.warning(f"UserRepository unavailable: {e}")
                db.mark_unavailable()
                return None
        return self._user_repo

    @staticmethod
    def generate_login_id(length: int = 12) -> str:
        alphabet = string.ascii_letters + string.digits
        return "".join(secrets.choice(alphabet) for _ in range(length))

    @staticmethod
    def deterministic_user_id(login_id: str) -> str:
        return str(uuid5(NAMESPACE_DNS, f"powerwords.user:{login_id}"))

    async def handle_login(self, login_id: Optional[str]) -> LoginResponse:
        clean_login = (login_id or "").strip()

        # 1. Try primary Supabase flow if database is available
        repo = self.user_repository
        if repo is not None:
            try:
                if clean_login:
                    user = await repo.get_user_by_login_id(clean_login)
                    if user:
                        await repo.update_last_login(str(user.id))
                        AuthService._memory_users_by_login[user.login_id] = str(user.id)
                        return LoginResponse(
                            success=True,
                            message="Login successful",
                            login_id=user.login_id,
                            user_id=str(user.id),
                            is_new_user=False,
                        )
                    # Auto-recreate if client had an old cached login_id not in current DB
                    created = await repo.create_user(clean_login)
                    if created:
                        AuthService._memory_users_by_login[created.login_id] = str(created.id)
                        return LoginResponse(
                            success=True,
                            message="Session restored",
                            login_id=created.login_id,
                            user_id=str(created.id),
                            is_new_user=False,
                        )
                else:
                    new_login_id = self.generate_login_id()
                    new_user = await repo.create_user(new_login_id)
                    if new_user:
                        AuthService._memory_users_by_login[new_user.login_id] = str(new_user.id)
                        return LoginResponse(
                            success=True,
                            message="New user created successfully",
                            login_id=new_user.login_id,
                            user_id=str(new_user.id),
                            is_new_user=True,
                        )
            except Exception as e:
                logger.warning(f"Supabase login error, falling back to stateless session: {e}")
                db.mark_unavailable()

        # 2. Stateless / In-Memory Fallback (when Supabase is paused)
        is_new = not bool(clean_login)
        final_login = clean_login if clean_login else self.generate_login_id()
        uid = AuthService._memory_users_by_login.get(final_login) or self.deterministic_user_id(final_login)
        AuthService._memory_users_by_login[final_login] = uid

        return LoginResponse(
            success=True,
            message="Login successful (cloud AI ready)",
            login_id=final_login,
            user_id=uid,
            is_new_user=is_new,
        )
