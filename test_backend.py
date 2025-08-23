"""
Test script for Finnish Learning Game Backend.
Tests the login functionality and database connection.
"""

import asyncio
import httpx
import json
from datetime import datetime


class BackendTester:
    """Tests the backend functionality."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """Initialize the tester with base URL."""
        self.base_url = base_url
        self.client = httpx.AsyncClient()
        self.test_login_id = None
    
    async def test_health_endpoints(self):
        """Test health check endpoints."""
        print("\n1. Testing Health Endpoints...")
        print("-" * 40)
        
        # Test root endpoint
        response = await self.client.get(f"{self.base_url}/")
        print(f"Root endpoint ({response.status_code}): {response.json()}")
        
        # Test health endpoint
        response = await self.client.get(f"{self.base_url}/health")
        print(f"Health endpoint ({response.status_code}): {response.json()}")
        
        # Test auth health
        response = await self.client.get(f"{self.base_url}/api/v1/auth/health")
        print(f"Auth health endpoint ({response.status_code}): {response.json()}")
    
    async def test_new_user_creation(self):
        """Test creating a new user without login_id."""
        print("\n2. Testing New User Creation...")
        print("-" * 40)
        
        # Send empty request to create new user
        response = await self.client.post(
            f"{self.base_url}/api/v1/auth/login",
            json={}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"Success! New user created:")
            print(f"  - Login ID: {data['login_id']}")
            print(f"  - User ID: {data['user_id']}")
            print(f"  - Is New User: {data['is_new_user']}")
            print(f"  - Message: {data['message']}")
            
            # Store login_id for next test
            self.test_login_id = data['login_id']
            return True
        else:
            print(f"Failed! Status: {response.status_code}")
            print(f"Error: {response.text}")
            return False
    
    async def test_existing_user_login(self):
        """Test logging in with existing login_id."""
        print("\n3. Testing Existing User Login...")
        print("-" * 40)
        
        if not self.test_login_id:
            print("Skipping - no test login_id available")
            return False
        
        # Send request with existing login_id
        response = await self.client.post(
            f"{self.base_url}/api/v1/auth/login",
            json={"login_id": self.test_login_id}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"Success! User logged in:")
            print(f"  - Login ID: {data['login_id']}")
            print(f"  - User ID: {data['user_id']}")
            print(f"  - Is New User: {data['is_new_user']}")
            print(f"  - Message: {data['message']}")
            return True
        else:
            print(f"Failed! Status: {response.status_code}")
            print(f"Error: {response.text}")
            return False
    
    async def test_invalid_login_id(self):
        """Test logging in with invalid login_id."""
        print("\n4. Testing Invalid Login ID...")
        print("-" * 40)
        
        # Send request with invalid login_id
        response = await self.client.post(
            f"{self.base_url}/api/v1/auth/login",
            json={"login_id": "invalid_test_id_12345"}
        )
        
        if response.status_code == 404:
            print(f"Expected behavior! User not found (404)")
            print(f"Error: {response.json()['detail']}")
            return True
        else:
            print(f"Unexpected status: {response.status_code}")
            print(f"Response: {response.text}")
            return False
    
    async def test_api_documentation(self):
        """Check if API documentation is available."""
        print("\n5. Checking API Documentation...")
        print("-" * 40)
        
        response = await self.client.get(f"{self.base_url}/docs")
        if response.status_code == 200:
            print(f"API documentation available at: {self.base_url}/docs")
        else:
            print(f"API documentation not available (may be disabled in production)")
    
    async def run_all_tests(self):
        """Run all tests in sequence."""
        print("="*60)
        print("Finnish Learning Game Backend Test Suite")
        print(f"Testing backend at: {self.base_url}")
        print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*60)
        
        try:
            # Run tests
            await self.test_health_endpoints()
            await self.test_new_user_creation()
            await self.test_existing_user_login()
            await self.test_invalid_login_id()
            await self.test_api_documentation()
            
            print("\n" + "="*60)
            print("All tests completed!")
            print("="*60)
            
        except httpx.ConnectError:
            print("\n" + "!"*60)
            print("ERROR: Cannot connect to backend!")
            print("Make sure the backend is running on", self.base_url)
            print("Run: py -m uvicorn app.main:app --reload")
            print("!"*60)
        except Exception as e:
            print(f"\nUnexpected error: {type(e).__name__}: {e}")
        finally:
            await self.client.aclose()


async def main():
    """Main function to run tests."""
    tester = BackendTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
