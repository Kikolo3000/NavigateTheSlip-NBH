#!/usr/bin/env python3
"""
Test script to verify the database and Gemini API setup.
Run this script to ensure all connections are working properly.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add the backend directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from db import db_client, DatabaseError
from gemini_client import gemini_client, GeminiError
from config import settings
import logging

logger = logging.getLogger(__name__)

async def test_database_connection():
    """Test database connection and basic operations"""
    print("🔍 Testing database connection...")
    
    try:
        # Test health check
        await db_client.health_check()
        print("✅ Database connection successful")
        
        # Test session creation
        test_topic = "Test topic for connection verification"
        session_id = await db_client.create_session(test_topic)
        print(f"✅ Session creation successful: {session_id}")
        
        # Test session retrieval
        session_data = await db_client.get_session(session_id)
        if session_data and session_data['topic'] == test_topic:
            print("✅ Session retrieval successful")
        else:
            print("❌ Session retrieval failed")
            return False
        
        # Test image saving
        test_images = [
            {
                'player_number': 1,
                'image_data': 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==',
                'is_spy': False
            },
            {
                'player_number': 2,
                'image_data': 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==',
                'is_spy': True
            }
        ]
        
        await db_client.save_images(session_id, test_images)
        print("✅ Image saving successful")
        
        # Test image retrieval
        retrieved_images = await db_client.get_images(session_id)
        if len(retrieved_images) == 2:
            print("✅ Image retrieval successful")
        else:
            print(f"❌ Image retrieval failed: expected 2 images, got {len(retrieved_images)}")
            return False
        
        # Test room update
        await db_client.update_room(session_id, 2, 3)
        print("✅ Room update successful")
        
        # Test completion marking
        await db_client.mark_complete(session_id)
        print("✅ Session completion marking successful")
        
        print("🎉 All database tests passed!")
        return True
        
    except DatabaseError as e:
        print(f"❌ Database test failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected database error: {e}")
        return False

async def test_gemini_connection():
    """Test Gemini API connection and basic operations"""
    print("\n🔍 Testing Gemini API connection...")
    
    try:
        # Test basic connection
        await gemini_client.test_connection()
        print("✅ Gemini API connection successful")
        
        # Test usage info
        usage_info = await gemini_client.get_usage_info()
        print(f"✅ Rate limit info: {usage_info['requests_remaining']} requests remaining")
        
        # Note: We're not testing actual image generation here to avoid using up API quota
        # during setup verification. The connection test above confirms the API is accessible.
        
        print("✅ Gemini API tests passed!")
        return True
        
    except GeminiError as e:
        print(f"❌ Gemini API test failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected Gemini API error: {e}")
        return False

async def test_environment_variables():
    """Test that all required environment variables are present"""
    print("\n🔍 Testing environment variables...")
    
    try:
        required_vars = ['GEMINI_API_KEY', 'SUPABASE_URL', 'SUPABASE_KEY']
        missing_vars = []
        
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)
        
        if missing_vars:
            print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
            print("📝 Please check your .env file and ensure all required variables are set")
            return False
        
        print("✅ All required environment variables are present")
        
        # Test settings loading
        print(f"✅ Settings loaded successfully:")
        print(f"   - Debug mode: {settings.debug}")
        print(f"   - Log level: {settings.log_level}")
        print(f"   - Max API requests per day: {settings.max_api_requests_per_day}")
        print(f"   - CORS origins: {len(settings.cors_origins)} configured")
        
        return True
        
    except Exception as e:
        print(f"❌ Environment variable test failed: {e}")
        return False

async def main():
    """Run all setup tests"""
    print("🚀 Navigate the Slip - Setup Verification")
    print("=" * 50)
    
    # Load environment variables
    try:
        from dotenv import load_dotenv
        load_dotenv()
        print("📁 Environment variables loaded from .env file")
    except ImportError:
        print("⚠️  python-dotenv not installed, using system environment variables")
    except Exception as e:
        print(f"⚠️  Could not load .env file: {e}")
    
    # Run tests
    env_test = await test_environment_variables()
    db_test = await test_database_connection() if env_test else False
    gemini_test = await test_gemini_connection() if env_test else False
    
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    print(f"   Environment Variables: {'✅ PASS' if env_test else '❌ FAIL'}")
    print(f"   Database Connection:   {'✅ PASS' if db_test else '❌ FAIL'}")
    print(f"   Gemini API Connection: {'✅ PASS' if gemini_test else '❌ FAIL'}")
    
    if all([env_test, db_test, gemini_test]):
        print("\n🎉 All tests passed! Your setup is ready for development.")
        print("\n📋 Next steps:")
        print("   1. Run the backend server: python -m uvicorn main:app --reload")
        print("   2. Open your browser to test the frontend")
        print("   3. Start developing your game features")
        return True
    else:
        print("\n❌ Some tests failed. Please check the error messages above.")
        print("\n🔧 Troubleshooting tips:")
        if not env_test:
            print("   - Copy .env.example to .env and fill in your API keys")
            print("   - Verify your Gemini API key at https://makersuite.google.com/app/apikey")
            print("   - Check your Supabase project settings for URL and anon key")
        if not db_test:
            print("   - Run the setup.sql script in your Supabase SQL editor")
            print("   - Verify your Supabase project is active and accessible")
        if not gemini_test:
            print("   - Check your Gemini API key is valid and has quota remaining")
            print("   - Ensure you have access to the required models")
        return False

if __name__ == "__main__":
    asyncio.run(main())