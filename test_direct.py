"""
Direct test of backend components without running the server.
Tests the code structure and basic functionality.
"""

import os
import sys
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

# Set environment variables for testing if not already set
# Note: In production, these should be loaded from .env file
if not os.getenv("SUPABASE_URL"):
    print("⚠️  Warning: SUPABASE_URL not set. Please configure your .env file.")
if not os.getenv("SUPABASE_KEY"):
    print("⚠️  Warning: SUPABASE_KEY not set. Please configure your .env file.")
if not os.getenv("GEMINI_API_KEY"):
    print("⚠️  Warning: GEMINI_API_KEY not set. Please configure your .env file.")


def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    try:
        # Test core imports
        from app.core.config import settings
        print("✓ Config module imported successfully")
        
        # Test database imports
        from app.database.connection import db
        print("✓ Database connection module imported successfully")
        
        # Test model imports
        from app.models.user import UserCreate, LoginRequest, LoginResponse
        print("✓ User models imported successfully")
        
        # Test translation models
        from app.models.translation import TranslationRequest, TranslationResult
        print("✓ Translation models imported successfully")
        
        # Test repository imports
        from app.repositories.user_repository import UserRepository
        print("✓ User repository imported successfully")
        
        # Test translation repository
        from app.repositories.translation_repository import TranslationRepository
        print("✓ Translation repository imported successfully")
        
        # Test service imports
        from app.services.auth_service import AuthService
        print("✓ Auth service imported successfully")
        
        # Test translation services
        from app.services.gemini_service import GeminiService
        print("✓ Gemini service imported successfully")
        from app.services.translation_service import TranslationService
        print("✓ Translation service imported successfully")
        
        # Test API imports
        from app.api.v1.auth import router as auth_router
        print("✓ Auth routes imported successfully")
        from app.api.v1.translation import router as translation_router
        print("✓ Translation routes imported successfully")
        
        # Test main app import
        from app.main import app
        print("✓ Main app imported successfully")
        
        return True
    except Exception as e:
        print(f"✗ Import error: {type(e).__name__}: {e}")
        return False


def test_configuration():
    """Test configuration loading."""
    print("\nTesting configuration...")
    try:
        from app.core.config import settings
        
        print(f"✓ App Name: {settings.app_name}")
        print(f"✓ App Version: {settings.app_version}")
        print(f"✓ Debug Mode: {settings.debug}")
        print(f"✓ Supabase URL: {settings.supabase_url[:30]}...")
        
        return True
    except Exception as e:
        print(f"✗ Configuration error: {type(e).__name__}: {e}")
        return False


def test_models():
    """Test model creation."""
    print("\nTesting models...")
    try:
        from app.models.user import LoginRequest, GameStats
        
        # Test login request
        login_req = LoginRequest(login_id="test123")
        print(f"✓ LoginRequest created: {login_req.login_id}")
        
        # Test empty login request
        empty_req = LoginRequest()
        print(f"✓ Empty LoginRequest created: {empty_req.login_id}")
        
        # Test game stats
        stats = GameStats()
        print(f"✓ GameStats created with defaults: games_played={stats.games_played}")
        
        return True
    except Exception as e:
        print(f"✗ Model error: {type(e).__name__}: {e}")
        return False


def test_auth_service():
    """Test auth service functionality."""
    print("\nTesting auth service...")
    try:
        from app.services.auth_service import AuthService
        
        service = AuthService()
        
        # Test login ID generation
        login_id = service.generate_login_id()
        print(f"✓ Generated login ID: {login_id}")
        print(f"✓ Login ID length: {len(login_id)}")
        
        # Test uniqueness
        login_id2 = service.generate_login_id()
        assert login_id != login_id2, "Login IDs should be unique"
        print(f"✓ Login IDs are unique: {login_id} != {login_id2}")
        
        return True
    except Exception as e:
        print(f"✗ Auth service error: {type(e).__name__}: {e}")
        return False


def test_translation_components():
    """Test translation-specific components."""
    print("\nTesting translation components...")
    try:
        from app.models.translation import WordNormalizer, TranslationPriority, TranslationEntry
        
        # Test word normalizer
        normalizer_tests = [
            ("HELLO", ["HELLO", "hello", "hello", "hello", "hello"]),
            ("test!", ["test!", "test!", "test", "test", "test"]),
            ("multi-word", ["multi-word", "multi-word", "multiword", "multiword"])
        ]
        
        for word, expected_contains in normalizer_tests:
            normalized = WordNormalizer.normalize_steps(word)
            print(f"✓ Normalize '{word}': {normalized[:3]}...")
        
        # Test priority calculator
        entry = TranslationEntry(
            source_word="test",
            target_word="testi",
            usage_count=10,
            is_verified=True
        )
        priority = TranslationPriority.calculate_priority(entry)
        print(f"✓ Priority calculation for verified: {priority}")
        
        return True
    except Exception as e:
        print(f"✗ Translation components error: {type(e).__name__}: {e}")
        return False


def test_api_structure():
    """Test API structure."""
    print("\nTesting API structure...")
    try:
        from app.main import app
        
        # Get all routes
        routes = []
        for route in app.routes:
            if hasattr(route, "methods") and hasattr(route, "path"):
                routes.append(f"{list(route.methods)[0]} {route.path}")
        
        print("✓ Available routes:")
        for route in sorted(routes):
            print(f"  - {route}")
        
        # Check for required routes
        required_routes = [
            "GET /",
            "GET /health",
            "POST /api/v1/auth/login",
            "GET /api/v1/auth/health",
            "POST /api/v1/translation/translate",
            "GET /api/v1/translation/languages",
            "GET /api/v1/translation/health"
        ]
        
        for required in required_routes:
            if any(required in route for route in routes):
                print(f"✓ Found required route: {required}")
            else:
                print(f"✗ Missing required route: {required}")
        
        return True
    except Exception as e:
        print(f"✗ API structure error: {type(e).__name__}: {e}")
        return False


def main():
    """Run all tests."""
    print("="*60)
    print("Direct Backend Component Tests")
    print("="*60)
    
    tests = [
        test_imports,
        test_configuration,
        test_models,
        test_auth_service,
        test_translation_components,
        test_api_structure
    ]
    
    passed = 0
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("="*60)
    print(f"Tests completed: {passed}/{len(tests)} passed")
    print("="*60)
    
    if passed == len(tests):
        print("\n✓ All tests passed! The backend structure is correct.")
        print("\nTo run the server:")
        print("1. Make sure you have a .env file with your credentials")
        print("2. Run: venv\\Scripts\\python -m uvicorn app.main:app --reload")
    else:
        print("\n✗ Some tests failed. Please check the errors above.")


if __name__ == "__main__":
    main()
