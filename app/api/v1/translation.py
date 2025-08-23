"""
Translation API routes.
Handles all translation-related endpoints.
"""

from fastapi import APIRouter, HTTPException, status, Depends
import logging
from app.models.translation import TranslationRequest, TranslationResult
from app.services.translation_service import TranslationService
from app.repositories.user_repository import UserRepository
from app.models.user import UserInDB

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/translation", tags=["Translation"])

# Initialize the translation service
translation_service = TranslationService()
user_repository = UserRepository()


async def validate_user(request: TranslationRequest) -> UserInDB:
    """
    Dependency function to validate that a user exists.
    
    Args:
        request: The translation request containing user_id
        
    Returns:
        UserInDB: The validated user object
        
    Raises:
        HTTPException: If user is not found
    """
    user = await user_repository.get_user_by_id(request.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid user ID: {request.user_id}. User not found in database."
        )
    return user


@router.post("/translate", response_model=TranslationResult, status_code=status.HTTP_200_OK)
async def translate(
    request: TranslationRequest,
    validated_user: UserInDB = Depends(validate_user)
) -> TranslationResult:
    """
    Translate a word from one language to another.
    
    The translation process follows these steps:
    1. Check database for existing translations
    2. Try various normalizations (lowercase, remove symbols, etc.)
    3. If not found, use Gemini AI for translation
    4. Save new translations to database
    
    Args:
        request: TranslationRequest containing:
            - original_language: Source language code (e.g., "fi")
            - translated_language: Target language code (e.g., "en")
            - word: The word to translate
            - context: Optional context for better translation
            - user_id: ID of the requesting user (must be valid)
        validated_user: UserInDB object (validated by dependency)
    
    Returns:
        TranslationResult with:
            - success: Whether translation was successful
            - translations: List of translations (max 2)
            - source_word: The original word
            - source_language: Source language code
            - target_language: Target language code
            - message: Optional status message
    """
    try:
        logger.info(
            f"Translation request: '{request.word}' from {request.original_language} "
            f"to {request.translated_language} by user {validated_user.login_id} (ID: {validated_user.id})"
        )
        
        # Validate language codes
        valid_languages = ['fi', 'en', 'sv', 'de', 'fr', 'es', 'ru', 'ja', 'zh', 'ko']
        if request.original_language not in valid_languages:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported source language: {request.original_language}"
            )
        if request.translated_language not in valid_languages:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported target language: {request.translated_language}"
            )
        
        # Perform translation
        result = await translation_service.translate(request)
        
        if not result.success:
            logger.warning(f"Translation failed: {result.message}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result.message or "Translation not found"
            )
        
        logger.info(
            f"Translation successful: '{request.word}' -> {result.translations}"
        )
        return result
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error in translate endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during translation"
        )


@router.get("/languages", status_code=status.HTTP_200_OK)
async def get_supported_languages():
    """
    Get list of supported languages for translation.
    
    Returns:
        Dict with supported language codes and their names
    """
    return {
        "languages": [
            {"code": "fi", "name": "Finnish"},
            {"code": "en", "name": "English"},
            {"code": "sv", "name": "Swedish"},
            {"code": "de", "name": "German"},
            {"code": "fr", "name": "French"},
            {"code": "es", "name": "Spanish"},
            {"code": "ru", "name": "Russian"},
            {"code": "ja", "name": "Japanese"},
            {"code": "zh", "name": "Chinese"},
            {"code": "ko", "name": "Korean"}
        ]
    }


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    """
    Health check endpoint for the translation service.
    
    Returns:
        Dict with service status
    """
    # Check if Gemini API is configured
    gemini_available = translation_service.gemini_service.api_key is not None
    
    return {
        "status": "healthy",
        "service": "translation",
        "gemini_api": "configured" if gemini_available else "not configured"
    }


# Admin endpoint for adding verified translations (optional, for future use)
@router.post("/admin/add-verified", status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def add_verified_translation(
    source_lang: str,
    target_lang: str,
    source_word: str,
    target_word: str,
    created_by: str,
    context: str = None,
    priority: int = 100
):
    """
    Add a verified translation (admin only).
    This endpoint should be protected with authentication in production.
    """
    success = await translation_service.add_verified_translation(
        source_lang=source_lang,
        target_lang=target_lang,
        source_word=source_word,
        target_word=target_word,
        created_by=created_by,
        context=context,
        priority=priority
    )
    
    if success:
        return {"message": "Verified translation added successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to add translation (may already exist)"
        )
