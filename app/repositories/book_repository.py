"""
Book repository for database operations.
Handles CRUD for AI-generated books.
"""

import logging
from typing import Optional
from app.database.connection import db
from app.models.book import BookInDB

logger = logging.getLogger(__name__)


class BookRepository:
    """Repository class for book-related DB operations."""

    def __init__(self):
        self.table_name = "ai_books"
        self.client = db.client

    async def create_book(self, book: BookInDB) -> Optional[BookInDB]:
        try:
            response = self.client.table(self.table_name).insert(book.to_dict()).execute()
            if response.data:
                return book
            return None
        except Exception as e:
            logger.error(f"Error inserting book: {e}")
            raise

    async def get_book_by_id(self, book_id: str) -> Optional[BookInDB]:
        try:
            response = self.client.table(self.table_name).select("*").eq("id", book_id).single().execute()
            if response.data:
                return BookInDB(**response.data)
            return None
        except Exception as e:
            logger.error(f"Error fetching book: {e}")
            raise
