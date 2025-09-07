#!/usr/bin/env python3
"""
Startup script for Navigate the Slip backend server.
Handles environment setup and server initialization.
"""

import sys
import os
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

def load_environment():
    """Load environment variables from .env file"""
    try:
        from dotenv import load_dotenv
        env_file = Path(__file__).parent / ".env"
        if env_file.exists():
            load_dotenv(env_file)
            print(f"✅ Loaded environment variables from {env_file}")
        else:
            print("⚠️  No .env file found. Using system environment variables.")
            print("   Create .env from .env.example if you haven't already.")
    except ImportError:
        print("⚠️  python-dotenv not installed. Using system environment variables.")

def check_requirements():
    """Check if required dependencies are installed"""
    required_packages = [
        'fastapi',
        'uvicorn',
        'supabase',
        'google-generativeai',
        'pydantic'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Missing required packages: {', '.join(missing_packages)}")
        print("   Install them with: pip install -r backend/requirements.txt")
        return False
    
    return True

def start_server():
    """Start the backend server"""
    load_environment()
    
    if not check_requirements():
        sys.exit(1)
    
    try:
        # Import after environment is loaded
        from backend.config import settings
        print(f"🚀 Starting Navigate the Slip backend server...")
        print(f"   Host: {settings.host}")
        print(f"   Port: {settings.port}")
        print(f"   Debug: {settings.debug}")
        print(f"   Log Level: {settings.log_level}")
        
        # Check if main.py exists
        main_file = backend_dir / "main.py"
        if not main_file.exists():
            print("⚠️  main.py not found. The backend API endpoints haven't been created yet.")
            print("   This script is ready to use once you create main.py with FastAPI app.")
            return
        
        # Start the server
        import uvicorn
        uvicorn.run(
            "backend.main:app",
            host=settings.host,
            port=settings.port,
            reload=settings.reload_on_change,
            log_level=settings.log_level.lower()
        )
        
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        print("\n🔧 Try running the setup test first:")
        print("   python backend/test_setup.py")
        sys.exit(1)

if __name__ == "__main__":
    start_server()