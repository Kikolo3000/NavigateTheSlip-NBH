"""
FastAPI backend for Navigate the Slip game.
Provides REST API endpoints for the spy detection game.
"""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from game_logic import GameLogic, calculate_estimated_time
from models import (ErrorResponse, GameStatus, GameStatusResponse,
                    GuessRequest, GuessResponse, ImagesResponse, PlayerImage,
                    StartGameRequest, StartGameResponse, SubmitTopicRequest,
                    SubmitTopicResponse)
from prompts import validate_topic

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global game logic instance
game_logic: GameLogic = None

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
    allow_origins=["http://localhost:3000", "http://localhost:8080", "*"],  # Add your frontend URLs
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
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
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
    Initialize a new game session.
    Returns a unique session_id for tracking the game.
    """
    try:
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
            message="Game session created successfully. Please submit a topic to begin."
        )

    except Exception as e:
        logger.error(f"Error starting game: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start game: {str(e)}"
        )

@app.post("/api/game/submit-topic", response_model=SubmitTopicResponse)
async def submit_topic(request: SubmitTopicRequest, background_tasks: BackgroundTasks):
    """
    Submit a topic and trigger image generation for the current room.
    """
    try:
        # Validate session
        if request.session_id not in game_logic.sessions:
            raise HTTPException(status_code=404, detail="Session not found")

        session = game_logic.sessions[request.session_id]

        # Validate session status
        if session["status"] != GameStatus.WAITING_FOR_TOPIC:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid session status: {session['status']}. Expected: {GameStatus.WAITING_FOR_TOPIC}"
            )

        # Validate topic
        is_valid, message = validate_topic(request.topic)
        if not is_valid:
            raise HTTPException(status_code=400, detail=message)

        # Get current room number
        current_room = session.get("current_room", 1)
        room_config = game_logic.get_room_config(current_room)

        # Update session status to generating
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
        logger.info(f"Starting background image generation for session {session_id}")

        # Generate all images for the room
        images = await game_logic.generate_room_images(topic, room_number, session_id)

        logger.info(f"Background image generation completed for session {session_id}")

    except Exception as e:
        logger.error(f"Background image generation failed for session {session_id}: {str(e)}")

        # Update session status to indicate failure
        if session_id in game_logic.sessions:
            game_logic.sessions[session_id]["status"] = GameStatus.GAME_FAILED
            game_logic.sessions[session_id]["error"] = str(e)

@app.get("/api/game/status/{session_id}", response_model=GameStatusResponse)
async def get_game_status(session_id: str):
    """
    Check the current status of a game session.
    Useful for polling during image generation.
    """
    try:
        if session_id not in game_logic.sessions:
            raise HTTPException(status_code=404, detail="Session not found")

        session_status = game_logic.get_session_status(session_id)
        session_data = game_logic.sessions[session_id]
        
        # Debug logging to understand what's happening
        logger.info(f"Session data type: {type(session_data)}, value: {session_data}")

        # Calculate progress if generating
        progress = None
        if session_status["status"] == GameStatus.GENERATING_IMAGES:
            # Simple progress estimation - in production you'd want more accurate tracking
            progress = 50  # Assume 50% progress during generation

        message_map = {
            GameStatus.WAITING_FOR_TOPIC: "Waiting for topic submission",
            GameStatus.GENERATING_IMAGES: "Generating images... Please wait",
            GameStatus.READY_FOR_DISPLAY: "Images ready for display",
            GameStatus.WAITING_FOR_GUESS: "Waiting for spy guess",
            GameStatus.ROOM_COMPLETED: "Room completed successfully",
            GameStatus.GAME_COMPLETED: "Game completed successfully!",
            GameStatus.GAME_FAILED: "Game failed. Please restart."
        }

        # Safely get error message - handle case where session_data might not be a dict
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
    Get generated images for a session.
    Only returns images when they are ready for display.
    """
    try:
        if session_id not in game_logic.sessions:
            raise HTTPException(status_code=404, detail="Session not found")

        session = game_logic.sessions[session_id]
        status = session["status"]

        # Check if images are ready
        if status not in [GameStatus.READY_FOR_DISPLAY, GameStatus.WAITING_FOR_GUESS]:
            raise HTTPException(
                status_code=400,
                detail=f"Images not ready. Current status: {status}"
            )

        images = game_logic.get_session_images(session_id)
        if not images:
            raise HTTPException(status_code=404, detail="No images found for session")

        # Update status to waiting for guess
        session["status"] = GameStatus.WAITING_FOR_GUESS

        room_config = session.get("room_config")
        current_room = getattr(room_config, "room_number", session.get("current_room", 1))

        return ImagesResponse(
            session_id=session_id,
            room_number=current_room,
            images=images,
            status=GameStatus.WAITING_FOR_GUESS,
            message=f"Room {current_room} images ready. Select the spy!"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting images: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get images: {str(e)}"
        )

@app.post("/api/game/guess", response_model=GuessResponse)
async def submit_guess(request: GuessRequest):
    """
    Submit a guess about who the spy is.
    Validates the guess and updates game status accordingly.
    """
    try:
        # Validate session
        if request.session_id not in game_logic.sessions:
            raise HTTPException(status_code=404, detail="Session not found")

        session = game_logic.sessions[request.session_id]

        # Validate session status
        if session["status"] != GameStatus.WAITING_FOR_GUESS:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid session status: {session['status']}. Expected: {GameStatus.WAITING_FOR_GUESS}"
            )

        # Validate guess
        room_config = session.get("room_config")
        if not room_config:
            raise HTTPException(status_code=400, detail="Room configuration not found")

        if request.guessed_player < 1 or request.guessed_player > room_config.player_count:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid player number. Must be between 1 and {room_config.player_count}"
            )

        # Validate the guess
        is_correct, spy_position, new_status = game_logic.validate_guess(
            request.session_id,
            request.guessed_player
        )

        # Prepare response
        if is_correct:
            if new_status == GameStatus.GAME_COMPLETED:
                message = "Congratulations! You've completed all rooms and saved the world!"
                next_room = None
            else:
                next_room = game_logic.advance_to_next_room(request.session_id)
                message = f"Correct! The spy was Player {spy_position}. Advancing to room {next_room}."
        else:
            message = f"Wrong! The spy was Player {spy_position}. Mission failed - the timeline collapsed."
            next_room = None

        logger.info(f"Guess submitted for session {request.session_id}: {request.guessed_player} (correct: {is_correct})")

        return GuessResponse(
            success=True,
            correct_guess=is_correct,
            spy_position=spy_position,
            status=new_status,
            message=message,
            next_room=next_room
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting guess: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to submit guess: {str(e)}"
        )

# Additional utility endpoints

@app.get("/api/game/sessions")
async def list_sessions():
    """List all active sessions (for debugging)."""
    return {
        "sessions": list(game_logic.sessions.keys()),
        "count": len(game_logic.sessions)
    }

@app.delete("/api/game/session/{session_id}")
async def delete_session(session_id: str):
    """Delete a session (for cleanup)."""
    if session_id in game_logic.sessions:
        del game_logic.sessions[session_id]
        return {"message": f"Session {session_id} deleted"}
    else:
        raise HTTPException(status_code=404, detail="Session not found")

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8000))

    logger.info(f"Starting Navigate the Slip API on port {port}")

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=True,
        log_level="info"
    )