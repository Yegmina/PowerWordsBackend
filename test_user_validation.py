"""
Test script to verify user validation in translation API.
Tests that only valid user IDs can access the translation endpoint.
"""

import asyncio
import httpx
import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api/v1"

async def test_user_validation():
    """Test user validation in translation API."""
    print("🧪 Testing User Validation in Translation API")
    print("=" * 50)
    
    async with httpx.AsyncClient() as client:
        
        # Test 1: Create a valid user first
        print("\n1️⃣ Creating a valid user...")
        login_response = await client.post(
            f"{API_BASE}/auth/login",
            json={}  # No login_id = create new user
        )
        
        if login_response.status_code == 200:
            login_data = login_response.json()
            valid_user_id = login_data.get("user_id")
            valid_login_id = login_data.get("login_id")
            print(f"✅ Created user: {valid_login_id} (ID: {valid_user_id})")
        else:
            print(f"❌ Failed to create user: {login_response.status_code}")
            return
        
        # Test 2: Try translation with valid user ID
        print("\n2️⃣ Testing translation with VALID user ID...")
        valid_translation_request = {
            "original_language": "fi",
            "translated_language": "en",
            "word": "kiitos",
            "context": "test context",
            "user_id": valid_user_id
        }
        
        valid_response = await client.post(
            f"{API_BASE}/translation/translate",
            json=valid_translation_request
        )
        
        if valid_response.status_code == 200:
            print("✅ Translation with valid user ID: SUCCESS")
            translation_data = valid_response.json()
            print(f"   Translations: {translation_data.get('translations', [])}")
        else:
            print(f"❌ Translation with valid user ID failed: {valid_response.status_code}")
            print(f"   Response: {valid_response.text}")
        
        # Test 3: Try translation with invalid user ID
        print("\n3️⃣ Testing translation with INVALID user ID...")
        invalid_translation_request = {
            "original_language": "fi",
            "translated_language": "en",
            "word": "hei",
            "context": "test context",
            "user_id": "invalid-user-id-12345"
        }
        
        invalid_response = await client.post(
            f"{API_BASE}/translation/translate",
            json=invalid_translation_request
        )
        
        if invalid_response.status_code == 401:
            print("✅ Translation with invalid user ID: CORRECTLY REJECTED")
            error_data = invalid_response.json()
            print(f"   Error: {error_data.get('detail', 'Unknown error')}")
        else:
            print(f"❌ Translation with invalid user ID should have been rejected!")
            print(f"   Status: {invalid_response.status_code}")
            print(f"   Response: {invalid_response.text}")
        
        # Test 4: Try translation with non-existent UUID
        print("\n4️⃣ Testing translation with non-existent UUID...")
        fake_uuid_request = {
            "original_language": "fi",
            "translated_language": "en",
            "word": "moi",
            "context": "test context",
            "user_id": "550e8400-e29b-41d4-a716-446655440000"  # Fake UUID
        }
        
        fake_uuid_response = await client.post(
            f"{API_BASE}/translation/translate",
            json=fake_uuid_request
        )
        
        if fake_uuid_response.status_code == 401:
            print("✅ Translation with fake UUID: CORRECTLY REJECTED")
            error_data = fake_uuid_response.json()
            print(f"   Error: {error_data.get('detail', 'Unknown error')}")
        else:
            print(f"❌ Translation with fake UUID should have been rejected!")
            print(f"   Status: {fake_uuid_response.status_code}")
            print(f"   Response: {fake_uuid_response.text}")
        
        # Test 5: Try translation with empty user ID
        print("\n5️⃣ Testing translation with empty user ID...")
        empty_user_request = {
            "original_language": "fi",
            "translated_language": "en",
            "word": "terve",
            "context": "test context",
            "user_id": ""
        }
        
        empty_user_response = await client.post(
            f"{API_BASE}/translation/translate",
            json=empty_user_request
        )
        
        if empty_user_response.status_code == 422:  # Validation error
            print("✅ Translation with empty user ID: CORRECTLY REJECTED (validation)")
            error_data = empty_user_response.json()
            print(f"   Error: {error_data.get('detail', 'Unknown error')}")
        else:
            print(f"❌ Translation with empty user ID should have been rejected!")
            print(f"   Status: {empty_user_response.status_code}")
            print(f"   Response: {empty_user_response.text}")
        
        # Test 6: Try translation without user_id field
        print("\n6️⃣ Testing translation without user_id field...")
        no_user_request = {
            "original_language": "fi",
            "translated_language": "en",
            "word": "näkemiin",
            "context": "test context"
            # Missing user_id field
        }
        
        no_user_response = await client.post(
            f"{API_BASE}/translation/translate",
            json=no_user_request
        )
        
        if no_user_response.status_code == 422:  # Validation error
            print("✅ Translation without user_id: CORRECTLY REJECTED (validation)")
            error_data = no_user_response.json()
            print(f"   Error: {error_data.get('detail', 'Unknown error')}")
        else:
            print(f"❌ Translation without user_id should have been rejected!")
            print(f"   Status: {no_user_response.status_code}")
            print(f"   Response: {no_user_response.text}")
    
    print("\n" + "=" * 50)
    print("🎯 User Validation Test Summary:")
    print("✅ Valid user IDs should work")
    print("❌ Invalid user IDs should be rejected (401)")
    print("❌ Non-existent UUIDs should be rejected (401)")
    print("❌ Empty user IDs should be rejected (422)")
    print("❌ Missing user_id field should be rejected (422)")

if __name__ == "__main__":
    print("🚀 Starting User Validation Tests...")
    print("Make sure the backend server is running on http://localhost:8000")
    print()
    
    try:
        asyncio.run(test_user_validation())
    except KeyboardInterrupt:
        print("\n⏹️  Test interrupted by user")
    except Exception as e:
        print(f"\n💥 Test failed with error: {e}")
        import traceback
        traceback.print_exc()
