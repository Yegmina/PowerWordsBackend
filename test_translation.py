"""
Test script for translation functionality.
Tests the translation endpoints and logic.
"""

import asyncio
import httpx
import json
from datetime import datetime


class TranslationTester:
    """Tests the translation functionality."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """Initialize the tester with base URL."""
        self.base_url = base_url
        self.client = httpx.AsyncClient()
        self.test_user_id = "test-user-123"
    
    async def test_translation_health(self):
        """Test translation health endpoint."""
        print("\n1. Testing Translation Health Endpoint...")
        print("-" * 40)
        
        response = await self.client.get(f"{self.base_url}/api/v1/translation/health")
        print(f"Translation health ({response.status_code}): {response.json()}")
        return response.status_code == 200
    
    async def test_supported_languages(self):
        """Test getting supported languages."""
        print("\n2. Testing Supported Languages...")
        print("-" * 40)
        
        response = await self.client.get(f"{self.base_url}/api/v1/translation/languages")
        if response.status_code == 200:
            data = response.json()
            print(f"Supported languages:")
            for lang in data.get("languages", []):
                print(f"  - {lang['code']}: {lang['name']}")
            return True
        else:
            print(f"Failed! Status: {response.status_code}")
            return False
    
    async def test_basic_translation(self):
        """Test basic word translation."""
        print("\n3. Testing Basic Translation (FI -> EN)...")
        print("-" * 40)
        
        test_words = [
            {"word": "moi", "expected": ["hi", "hello"]},
            {"word": "kiitos", "expected": ["thank you", "thanks"]},
            {"word": "kissa", "expected": ["cat"]},
        ]
        
        for test in test_words:
            request_data = {
                "original_language": "fi",
                "translated_language": "en",
                "word": test["word"],
                "user_id": self.test_user_id
            }
            
            response = await self.client.post(
                f"{self.base_url}/api/v1/translation/translate",
                json=request_data
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ '{test['word']}' -> {data['translations']}")
                print(f"  Success: {data['success']}")
                if data.get('message'):
                    print(f"  Message: {data['message']}")
            else:
                print(f"✗ Failed to translate '{test['word']}': {response.status_code}")
                print(f"  Error: {response.text}")
    
    async def test_translation_with_context(self):
        """Test translation with context."""
        print("\n4. Testing Translation with Context...")
        print("-" * 40)
        
        request_data = {
            "original_language": "fi",
            "translated_language": "en",
            "word": "pankki",
            "context": "Istun puiston penkillä",  # "I sit on the park bench"
            "user_id": self.test_user_id
        }
        
        response = await self.client.post(
            f"{self.base_url}/api/v1/translation/translate",
            json=request_data
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ With context: '{request_data['word']}' -> {data['translations']}")
            print(f"  Context: {request_data['context']}")
        else:
            print(f"✗ Failed: {response.status_code}")
            print(f"  Error: {response.text}")
    
    async def test_normalization_steps(self):
        """Test word normalization."""
        print("\n5. Testing Word Normalization...")
        print("-" * 40)
        
        test_variations = [
            "KIITOS",      # Uppercase
            "kiitos!",     # With punctuation
            "k i i t o s", # With spaces
            "kiitos-",     # With hyphen
        ]
        
        for word in test_variations:
            request_data = {
                "original_language": "fi",
                "translated_language": "en",
                "word": word,
                "user_id": self.test_user_id
            }
            
            response = await self.client.post(
                f"{self.base_url}/api/v1/translation/translate",
                json=request_data
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ '{word}' -> {data['translations']}")
            else:
                print(f"✗ Failed to normalize '{word}': {response.status_code}")
    
    async def test_invalid_language(self):
        """Test with invalid language code."""
        print("\n6. Testing Invalid Language Code...")
        print("-" * 40)
        
        request_data = {
            "original_language": "xx",  # Invalid
            "translated_language": "en",
            "word": "test",
            "user_id": self.test_user_id
        }
        
        response = await self.client.post(
            f"{self.base_url}/api/v1/translation/translate",
            json=request_data
        )
        
        if response.status_code == 400:
            print(f"✓ Correctly rejected invalid language (400)")
            print(f"  Error: {response.json()['detail']}")
            return True
        else:
            print(f"✗ Unexpected status: {response.status_code}")
            return False
    
    async def test_multiple_translations(self):
        """Test getting multiple translations for a word."""
        print("\n7. Testing Multiple Translations...")
        print("-" * 40)
        
        # First, let's try to get a word that might have multiple meanings
        request_data = {
            "original_language": "fi",
            "translated_language": "en",
            "word": "pallo",  # Can mean "ball" or "sphere"
            "user_id": self.test_user_id
        }
        
        response = await self.client.post(
            f"{self.base_url}/api/v1/translation/translate",
            json=request_data
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Translations for '{request_data['word']}':")
            for i, trans in enumerate(data['translations'], 1):
                print(f"  {i}. {trans}")
            print(f"  Total translations returned: {len(data['translations'])}")
        else:
            print(f"✗ Failed: {response.status_code}")
    
    async def run_all_tests(self):
        """Run all translation tests."""
        print("="*60)
        print("Translation Feature Test Suite")
        print(f"Testing backend at: {self.base_url}")
        print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*60)
        
        try:
            # Run tests
            await self.test_translation_health()
            await self.test_supported_languages()
            await self.test_basic_translation()
            await self.test_translation_with_context()
            await self.test_normalization_steps()
            await self.test_invalid_language()
            await self.test_multiple_translations()
            
            print("\n" + "="*60)
            print("Translation tests completed!")
            print("="*60)
            print("\nNOTE: Some tests may use Gemini API for translations")
            print("if words are not in the database yet.")
            
        except httpx.ConnectError:
            print("\n" + "!"*60)
            print("ERROR: Cannot connect to backend!")
            print("Make sure the backend is running on", self.base_url)
            print("Run: venv\\Scripts\\python -m uvicorn app.main:app --reload")
            print("!"*60)
        except Exception as e:
            print(f"\nUnexpected error: {type(e).__name__}: {e}")
        finally:
            await self.client.aclose()


async def main():
    """Main function to run tests."""
    tester = TranslationTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
