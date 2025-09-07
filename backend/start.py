#!/usr/bin/env python3
"""
Simple startup script for Navigate the Slip backend.
Handles environment setup and starts the FastAPI server.
"""

import os
import sys
from pathlib import Path

def check_environment():
    """Check if environment is properly configured."""
    env_file = Path(__file__).parent / '.env'
    
    if not env_file.exists():
        print("❌ .env file not found!")
        print("📋 Please copy .env.example to .env and configure your API key:")
        print("   cp .env.example .env")
        print("   # Then edit .env and add your GEMINI_API_KEY")
        return False
    
    # Load environment variables
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
    except ImportError:
        print("❌ python-dotenv not installed. Installing...")
        os.system(f"{sys.executable} -m pip install python-dotenv")
        from dotenv import load_dotenv
        load_dotenv(env_file)
    
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key or api_key == 'your_gemini_api_key_here':
        print("❌ GEMINI_API_KEY not configured in .env file!")
        print("🔑 Please get your API key from: https://ai.google.dev/")
        print("📝 Then update your .env file with: GEMINI_API_KEY=your_actual_key")
        return False
    
    print("✅ Environment configured successfully")
    return True

def install_dependencies():
    """Install required dependencies if needed."""
    try:
        import fastapi
        import uvicorn
        import google.genai
        print("✅ All dependencies already installed")
        return True
    except ImportError:
        print("📦 Installing dependencies...")
        requirements_file = Path(__file__).parent / 'requirements.txt'
        if requirements_file.exists():
            os.system(f"{sys.executable} -m pip install -r {requirements_file}")
            print("✅ Dependencies installed")
            return True
        else:
            print("❌ requirements.txt not found")
            return False

def start_server():
    """Start the FastAPI server."""
    try:
        import uvicorn
        port = int(os.getenv('PORT', 8000))
        
        print(f"🚀 Starting Navigate the Slip API server on port {port}")
        print(f"📖 API Documentation: http://localhost:{port}/docs")
        print(f"🔍 Health Check: http://localhost:{port}/health")
        print("Press Ctrl+C to stop the server")
        print("-" * 50)
        
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=port,
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped")
    except Exception as e:
        print(f"❌ Failed to start server: {e}")

def main():
    """Main startup function."""
    print("🎮 Navigate the Slip - Backend Server")
    print("=" * 40)
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ required")
        sys.exit(1)
    
    # Change to script directory
    os.chdir(Path(__file__).parent)
    
    # Check environment
    if not check_environment():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        sys.exit(1)
    
    # Start server
    start_server()

if __name__ == "__main__":
    main()