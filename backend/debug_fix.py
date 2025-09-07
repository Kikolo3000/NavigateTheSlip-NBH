#!/usr/bin/env python3
"""
Debug script to understand and fix the RoomConfig error.
This will help identify where the session is being corrupted.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from models import RoomConfig, GameStatus
from game_logic import GameLogic

def test_session_structure():
    """Test what's happening with the session structure"""
    
    # Create a mock game logic instance
    game_logic = GameLogic("test_key")
    
    # Simulate what happens during the game flow
    session_id = "test_session_123"
    
    # 1. Initial session creation (from main.py start_game)
    game_logic.sessions[session_id] = {
        "status": GameStatus.WAITING_FOR_TOPIC,
        "created_at": "2024-01-01T00:00:00",
        "current_room": 1
    }
    print(f"After start_game: type={type(game_logic.sessions[session_id])}")
    print(f"  Contents: {game_logic.sessions[session_id]}")
    
    # 2. What happens in generate_room_images (from game_logic.py line 77)
    room_config = RoomConfig(room_number=1, player_count=4, spy_position=2)
    game_logic.sessions[session_id] = {
        "topic": "test topic",
        "room_config": room_config,
        "style": "test style",
        "status": GameStatus.GENERATING_IMAGES
    }
    print(f"\nAfter generate_room_images start: type={type(game_logic.sessions[session_id])}")
    print(f"  Contents: {game_logic.sessions[session_id]}")
    print(f"  room_config type: {type(game_logic.sessions[session_id]['room_config'])}")
    
    # 3. Try to call get_session_status
    try:
        print("\nCalling get_session_status...")
        status = game_logic.get_session_status(session_id)
        print(f"  Success! Status: {status}")
    except Exception as e:
        print(f"  ERROR: {e}")
        print(f"  Session type at error: {type(game_logic.sessions[session_id])}")
        
        # Check if session is still a dict
        if isinstance(game_logic.sessions[session_id], dict):
            print("  Session is still a dict")
            session = game_logic.sessions[session_id]
            print(f"  Trying to get room_config...")
            try:
                room_config = session.get("room_config")
                print(f"    Success! room_config type: {type(room_config)}")
            except AttributeError as ae:
                print(f"    AttributeError: {ae}")
                print(f"    Session is actually type: {type(session)}")
                print(f"    Session value: {session}")
        else:
            print(f"  Session is NOT a dict! It's: {type(game_logic.sessions[session_id])}")

if __name__ == "__main__":
    test_session_structure()