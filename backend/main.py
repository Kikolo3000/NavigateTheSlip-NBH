"""
Fixed version of main.py for Navigate the Slip game.
This version includes comprehensive fixes for the RoomConfig .get() error.
"""

import os
import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

from models import (
    StartGameRequest, StartGameResponse, SubmitTopicRequest, SubmitTopicResponse,
    GuessRequest, GuessResponse, GameStatusResponse, ImagesResponse,
    ErrorResponse, GameStatus, PlayerImage
)
from game_logic import GameLogic, calculate_estimated_time
from prompts import validate_topic

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global game logic instance
game_logic: Optional[GameLogic] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global game_logic
    
    # Startup
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY environment variable is required")
        raise RuntimeError("GEMINI_API_KEY environment variable is required")
    
    game_logic = GameLogic(api_key)
    logger.info("Game logic initialized successfully")
    
    yield
    
    # Shutdown
    logger.info("Application shutting down")

# Create FastAPI app
app = FastAPI(
    title="Navigate the Slip API",
    description="Backend API for the Navigate the Slip spy detection game",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8080", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Global exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal server error",
            detail=str(exc)
        ).model_dump()
    )

# Mount static files (frontend)
project_root = os.path.dirname(os.path.dirname(__file__))
frontend_path = os.path.join(project_root, "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")
    
    # Serve index.html at root
    @app.get("/")
    async def serve_frontend():
        """Serve the frontend index.html"""
        from fastapi.responses import FileResponse
        index_path = os.path.join(frontend_path, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        else:
            return {"message": "Navigate the Slip API is running", "version": "1.0.0", "error": "Frontend not found"}

    # Serve favicon if present at project root
    favicon_path = os.path.join(project_root, 'favicon.ico')
    if os.path.exists(favicon_path):
        @app.get('/favicon.ico')
        async def favicon():
            return FileResponse(favicon_path)
else:
    @app.get("/")
    async def root():
        """Health check endpoint when frontend is not available."""
        return {"message": "Navigate the Slip API is running", "version": "1.0.0", "note": "Frontend directory not found"}

@app.get("/health")
async def health_check():
    """Detailed health check."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "game_logic_initialized": game_logic is not None
    }

@app.post("/api/game/start", response_model=StartGameResponse)
async def start_game(request: StartGameRequest):
    """
    Start a new game session.
    Returns a unique session ID for tracking the game.
    """
    try:
        if game_logic is None:
            raise RuntimeError("Game logic not initialized")
        # Create new session with unique ID
        session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{os.urandom(4).hex()}"
        # Initialize session in game logic
        game_logic.sessions[session_id] = {
            "status": GameStatus.WAITING_FOR_TOPIC,
            "created_at": datetime.now().isoformat(),
            "current_room": 1
        }
        logger.info(f"Started new game session: {session_id}")
        return StartGameResponse(
            session_id=session_id,
            status=GameStatus.WAITING_FOR_TOPIC,
            message="Game session created. Please submit a topic."
        )
    except Exception as e:
        logger.error(f"Error starting game: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start game: {str(e)}")

@app.post("/api/game/submit-topic", response_model=SubmitTopicResponse)
async def submit_topic(request: SubmitTopicRequest, background_tasks: BackgroundTasks):
    """
    Submit the secret topic for the current room.
    Triggers background image generation for all players.
    """
    try:
        # Validate session exists
        if game_logic is None or request.session_id not in game_logic.sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = game_logic.sessions[request.session_id]
        
        # Check if session is ready for topic
        if session["status"] not in [GameStatus.WAITING_FOR_TOPIC, GameStatus.ROOM_COMPLETED]:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot submit topic in current state: {session['status']}"
            )
        
        # Validate topic
        if not validate_topic(request.topic):
            raise HTTPException(status_code=400, detail="Invalid topic format")
        
        # Get current room number safely
        current_room = session.get("current_room", 1) if isinstance(session, dict) else 1
        room_config = game_logic.get_room_config(current_room)
        
        # Update session status
        session["status"] = GameStatus.GENERATING_IMAGES
        session["topic"] = request.topic
        
        # Calculate estimated time
        estimated_time = calculate_estimated_time(room_config.player_count)
        
        # Start image generation in background
        background_tasks.add_task(
            generate_images_background,
            request.session_id,
            request.topic,
            current_room
        )
        
        logger.info(f"Topic submitted for session {request.session_id}: {request.topic}")
        
        return SubmitTopicResponse(
            success=True,
            status=GameStatus.GENERATING_IMAGES,
            message=f"Topic received. Generating {room_config.player_count} images for room {current_room}...",
            room_number=current_room,
            player_count=room_config.player_count,
            estimated_time_seconds=estimated_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting topic: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to submit topic: {str(e)}"
        )

async def generate_images_background(session_id: str, topic: str, room_number: int):
    """Background task for image generation."""
    try:
        if game_logic is None:
            logger.error("Game logic not initialized in background task")
            return
        logger.info(f"Starting background image generation for session {session_id}")
        await game_logic.generate_room_images(topic, room_number, session_id)
        logger.info(f"Background image generation completed for session {session_id}")
    except Exception as e:
        logger.error(f"Background image generation failed for session {session_id}: {str(e)}")
        if game_logic and session_id in game_logic.sessions:
            game_logic.sessions[session_id]["status"] = GameStatus.GAME_FAILED
            game_logic.sessions[session_id]["error"] = str(e)

@app.get("/api/game/status/{session_id}", response_model=GameStatusResponse)
async def get_game_status(session_id: str):
    """
    Check the current status of a game session.
    Useful for polling during image generation.
    """
    try:
        if game_logic is None or session_id not in game_logic.sessions:
            raise HTTPException(status_code=404, detail="Session not found")

        # FIXED: Safely get session status without calling .get() on non-dict objects
        try:
            session_status = game_logic.get_session_status(session_id)
        except AttributeError as ae:
            # If get_session_status fails due to AttributeError, handle it gracefully
            logger.error(f"AttributeError in get_session_status: {ae}")
            
            # Try to recover by accessing the session directly
            session_data = game_logic.sessions[session_id]
            
            # Build status manually if session is corrupted
            if not isinstance(session_data, dict):
                logger.error(f"Session {session_id} is not a dict! Type: {type(session_data)}")
                # Try to recover
                session_status = {
                    "session_id": session_id,
                    "status": GameStatus.GAME_FAILED,
                    "current_room": 1,
                    "topic": None,
                    "player_count": None,
                    "spy_position": None
                }
            else:
                # Session is a dict, build status manually
                room_config = session_data.get("room_config")
                session_status = {
                    "session_id": session_id,
                    "status": session_data.get("status", GameStatus.GAME_FAILED),
                    "current_room": getattr(room_config, "room_number", session_data.get("current_room", 1)) if room_config else session_data.get("current_room", 1),
                    "topic": session_data.get("topic"),
                    "player_count": getattr(room_config, "player_count", None) if room_config else None,
                    "spy_position": getattr(room_config, "spy_position", None) if room_config else None
                }
        
        # Get session data for error message
        session_data = game_logic.sessions.get(session_id, {})
        
        # Calculate progress if generating
        progress = None
        if session_status["status"] == GameStatus.GENERATING_IMAGES:
            progress = 50  # Simple progress estimation
        
        message_map = {
            GameStatus.WAITING_FOR_TOPIC: "Waiting for topic submission",
            GameStatus.GENERATING_IMAGES: "Generating images... Please wait",
            GameStatus.READY_FOR_DISPLAY: "Images ready for display",
            GameStatus.WAITING_FOR_GUESS: "Waiting for spy guess",
            GameStatus.ROOM_COMPLETED: "Room completed successfully",
            GameStatus.GAME_COMPLETED: "Game completed successfully!",
            GameStatus.GAME_FAILED: "Game failed. Please restart."
        }
        
        # Safely get error message
        error_message = ""
        if isinstance(session_data, dict):
            error_message = session_data.get("error", "")
        
        base_message = message_map.get(session_status["status"], "Unknown status")
        
        if error_message:
            base_message += f" Error: {error_message}"
        
        return GameStatusResponse(
            session_id=session_id,
            status=session_status["status"],
            current_room=session_status["current_room"],
            message=base_message,
            progress_percentage=progress
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting game status: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get game status: {str(e)}"
        )

@app.get("/api/game/images/{session_id}", response_model=ImagesResponse)
async def get_images(session_id: str):
    """
    Get generated images for the current room.
    Only available after generation is complete.
    """
    try:
        if game_logic is None:
            raise HTTPException(status_code=500, detail="Game logic not initialized")
        images = game_logic.get_session_images(session_id)
        if images is None:
            raise HTTPException(status_code=404, detail="Session not found or images not ready")
        session_data = game_logic.sessions.get(session_id, {})
        room_number = 1
        if isinstance(session_data, dict):
            room_config = session_data.get("room_config")
            if room_config:
                room_number = getattr(room_config, "room_number", 1)
            else:
                room_number = session_data.get("current_room", 1)
        if isinstance(session_data, dict):
            session_data["status"] = GameStatus.WAITING_FOR_GUESS
        return ImagesResponse(
            session_id=session_id,
            room_number=room_number,
            images=images,
            status=GameStatus.WAITING_FOR_GUESS,
            message="Images ready. Please identify the spy."
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting images: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get images: {str(e)}")

@app.post("/api/game/guess", response_model=GuessResponse)
async def submit_guess(request: GuessRequest):
    """
    Submit a guess about which player is the spy.
    """
    try:
        if game_logic is None:
            raise HTTPException(status_code=500, detail="Game logic not initialized")
        is_correct, spy_position, new_status = game_logic.validate_guess(
            request.session_id,
            request.guessed_player
        )
        
        # Determine next room if correct
        next_room = None
        if is_correct and new_status == GameStatus.ROOM_COMPLETED:
            session = game_logic.sessions.get(request.session_id, {})
            if isinstance(session, dict):
                room_config = session.get("room_config") if isinstance(session, dict) else None
                if room_config:
                    current_room = getattr(room_config, "room_number", 1)
                else:
                    current_room = session.get("current_room", 1) if isinstance(session, dict) else 1
                
                if current_room < 3:
                    next_room = current_room + 1
                    # Prepare session for next room
                    next_room_number = game_logic.advance_to_next_room(request.session_id)
                    if next_room_number:
                        next_room = next_room_number
        
        message = ""
        if is_correct:
            if new_status == GameStatus.GAME_COMPLETED:
                message = "Congratulations! You've identified all spies and completed the mission!"
            else:
                message = f"Correct! The spy was player {spy_position}. Advancing to room {next_room}."
        else:
            message = f"Wrong! The spy was player {spy_position}. Game over."
        
        return GuessResponse(
            success=True,
            correct_guess=is_correct,
            spy_position=spy_position,
            status=new_status,
            message=message,
            next_room=next_room
        )
        
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        logger.error(f"Error processing guess: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to process guess: {str(e)}")

@app.get("/api/game/sessions")
async def list_sessions():
    """Debug endpoint to list all active sessions."""
    if game_logic is None:
        return {"sessions": [], "count": 0, "error": "Game logic not initialized"}
    return {"sessions": list(game_logic.sessions.keys()), "count": len(game_logic.sessions)}

@app.get("/api/config")
async def get_config():
    """Get API configuration."""
    return {
        "max_rooms": 3,
        "room_configs": {
            "1": {"players": 4},
            "2": {"players": 5},
            "3": {"players": 6}
        },
        "api_version": "1.0.0"
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port, reload=True)