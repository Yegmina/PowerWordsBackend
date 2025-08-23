"""
Test Supabase connection directly
"""
import os

# Load environment variables (or set directly for testing)
url: str = os.environ.get("SUPABASE_URL", "your_supabase_url_here")
key: str = os.environ.get("SUPABASE_KEY", "your_supabase_key_here")

if url == "your_supabase_url_here" or key == "your_supabase_key_here":
    print("⚠️  Warning: Please set SUPABASE_URL and SUPABASE_KEY environment variables")
    print("   You can do this by creating a .env file or setting them in your environment")
    exit(1)

try:
    from supabase import create_client, Client
    
    # Try simple connection
    print("Attempting to create Supabase client...")
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_KEY")
    
    client = create_client(url, key)
    print("✓ Client created successfully")
    
    # Try a simple query
    print("\nAttempting to query users table...")
    result = client.table("users").select("*").limit(1).execute()
    print(f"✓ Query successful. Row count: {len(result.data)}")
    
except Exception as e:
    print(f"✗ Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
