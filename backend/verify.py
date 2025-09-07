#!/usr/bin/env python3
"""
Verification script for Navigate the Slip backend.
Checks if all files are present and code structure is correct.
"""

import os
import sys
from pathlib import Path

def check_files():
    """Check if all required files exist."""
    required_files = [
        'main.py',
        'models.py', 
        'game_logic.py',
        'prompts.py',
        'requirements.txt',
        '.env.example',
        'README.md',
        'start.py'
    ]
    
    backend_dir = Path(__file__).parent
    missing_files = []
    
    for file in required_files:
        file_path = backend_dir / file
        if file_path.exists():
            print(f"✅ {file}")
        else:
            print(f"❌ {file}")
            missing_files.append(file)
    
    return len(missing_files) == 0

def check_imports():
    """Check if core modules can be imported."""
    print("\n🔍 Checking imports...")
    
    try:
        # Change to backend directory for imports
        sys.path.insert(0, str(Path(__file__).parent))
        
        import models
        print("✅ models.py imports successfully")
        
        import prompts
        print("✅ prompts.py imports successfully")
        
        # Check if key classes exist
        from models import GameStatus, StartGameRequest, StartGameResponse
        print("✅ Key models exist")
        
        from prompts import DRAWING_STYLES, get_first_player_prompt
        print("✅ Key prompt functions exist")
        print(f"✅ Found {len(DRAWING_STYLES)} drawing styles")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def check_api_structure():
    """Check if the main FastAPI app structure is correct."""
    print("\n🔍 Checking API structure...")
    
    try:
        import main
        
        # Check if FastAPI app exists
        if hasattr(main, 'app'):
            print("✅ FastAPI app exists")
        else:
            print("❌ FastAPI app not found")
            return False
            
        # Check if key endpoints exist (by checking function names)
        endpoints = [
            'start_game',
            'submit_topic', 
            'get_game_status',
            'get_images',
            'submit_guess'
        ]
        
        for endpoint in endpoints:
            if hasattr(main, endpoint):
                print(f"✅ Endpoint function: {endpoint}")
            else:
                print(f"❌ Missing endpoint function: {endpoint}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error checking API structure: {e}")
        return False

def check_game_logic():
    """Check if game logic functions exist."""
    print("\n🔍 Checking game logic...")
    
    try:
        from game_logic import GameLogic, calculate_estimated_time
        print("✅ GameLogic class exists")
        print("✅ Helper functions exist")
        
        # Test room configuration
        dummy_api_key = "test_key"
        game = GameLogic(dummy_api_key)
        
        room_config = game.get_room_config(1)
        print(f"✅ Room 1 config: {room_config.player_count} players")
        
        spy_pos = game.assign_spy(4)
        print(f"✅ Spy assignment works: position {spy_pos}")
        
        style = game.get_random_style()
        print(f"✅ Random style selection: {style[:30]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ Error checking game logic: {e}")
        return False

def main():
    """Main verification function."""
    print("🎮 Navigate the Slip - Backend Verification")
    print("=" * 45)
    
    all_good = True
    
    print("\n📁 Checking files...")
    if not check_files():
        all_good = False
    
    if not check_imports():
        all_good = False
        
    if not check_api_structure():
        all_good = False
        
    if not check_game_logic():
        all_good = False
    
    print("\n" + "=" * 45)
    if all_good:
        print("🎉 All checks passed! Backend is ready.")
        print("\n📋 Next steps:")
        print("1. Copy .env.example to .env")
        print("2. Add your GEMINI_API_KEY to .env")
        print("3. Run: python start.py")
        print("4. Visit: http://localhost:8000/docs")
    else:
        print("❌ Some checks failed. Please review the errors above.")
        sys.exit(1)

if __name__ == "__main__":
    main()