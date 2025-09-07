"""FastAPI application for Navigate the Slip.

Cleaned up after removal of legacy duplicates and Supabase integration.
Provides game session management and AI-powered image workflows.
"""

from __future__ import annotations
import os
import logging
from datetime import datetime
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

from .models import (
    StartGameRequest, StartGameResponse, SubmitTopicRequest, SubmitTopicResponse,
    GuessRequest, GuessResponse, GameStatusResponse, ImagesResponse,
    ErrorResponse, GameStatus, PlayerImage
)
from .game_logic import GameLogic, calculate_estimated_time
from .prompts import validate_topic

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

game_logic: Optional[GameLogic] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global game_logic
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY environment variable is required")
        raise RuntimeError("GEMINI_API_KEY environment variable is required")
    game_logic = GameLogic(api_key)
    logger.info("Game logic initialized")
    yield
    logger.info("Application shutdown")

app = FastAPI(
    title="Navigate the Slip API",
    description="Backend API for the Navigate the Slip spy detection game",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):  # type: ignore
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(error="Internal server error", detail=str(exc)).model_dump()
    )

project_root = os.path.dirname(os.path.dirname(__file__))
frontend_path = os.path.join(project_root, "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

    @app.get("/")
    async def serve_index():
        index_path = os.path.join(frontend_path, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return {"message": "Navigate the Slip API running", "frontend": "index.html missing"}

    favicon_path = os.path.join(project_root, "favicon.ico")
    if os.path.exists(favicon_path):
        @app.get("/favicon.ico")
        async def favicon():  # pragma: no cover
            return FileResponse(favicon_path)
else:
    @app.get("/")
    async def root_no_frontend():  # pragma: no cover
        return {"message": "Navigate the Slip API running", "frontend": "not found"}

@app.get("/health")
async def health_root():
    return {
        "status": "healthy",
        "game_logic_initialized": game_logic is not None,
        "version": "1.0.0"
    }

@app.get("/api/health")
async def api_health():
    return await health_root()

@app.post("/api/game/start", response_model=StartGameResponse)
async def start_game(_: StartGameRequest):
    try:
        if game_logic is None:
            raise RuntimeError("Game logic not initialized")
        session_id = f"session_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{os.urandom(4).hex()}"
        game_logic.sessions[session_id] = {
            "status": GameStatus.WAITING_FOR_TOPIC,
            "created_at": datetime.utcnow().isoformat(),
            "current_room": 1,
        }
        return StartGameResponse(
            session_id=session_id,
            status=GameStatus.WAITING_FOR_TOPIC,
            message="Game session created. Submit a topic.",
        )
    except Exception as e:  # pragma: no cover
        logger.error(f"Start game failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start game: {e}")

@app.post("/api/game/submit-topic", response_model=SubmitTopicResponse)
async def submit_topic(req: SubmitTopicRequest, background: BackgroundTasks):
    try:
        if game_logic is None or req.session_id not in game_logic.sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        session = game_logic.sessions[req.session_id]
        if session["status"] not in [GameStatus.WAITING_FOR_TOPIC, GameStatus.ROOM_COMPLETED]:
            raise HTTPException(status_code=400, detail=f"Invalid state: {session['status']}")
        if not validate_topic(req.topic):
            raise HTTPException(status_code=400, detail="Invalid topic format")
        current_room = session.get("current_room", 1)
        room_config = game_logic.get_room_config(current_room)
        session["status"] = GameStatus.GENERATING_IMAGES
        session["topic"] = req.topic
        est = calculate_estimated_time(room_config.player_count)
        background.add_task(generate_images_background, req.session_id, req.topic, current_room)
        return SubmitTopicResponse(
            success=True,
            status=GameStatus.GENERATING_IMAGES,
            message=f"Generating {room_config.player_count} images for room {current_room}...",
            room_number=current_room,
            player_count=room_config.player_count,
            estimated_time_seconds=est,
        )
    except HTTPException:
        raise
    except Exception as e:  # pragma: no cover
        logger.error(f"Submit topic failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to submit topic: {e}")

async def generate_images_background(session_id: str, topic: str, room_number: int):
    try:
        if game_logic is None:
            return
        await game_logic.generate_room_images(topic, room_number, session_id)
    except Exception as e:  # pragma: no cover
        logger.error(f"Background generation failed: {e}")
        if session_id in game_logic.sessions:
            game_logic.sessions[session_id]["status"] = GameStatus.GAME_FAILED
            game_logic.sessions[session_id]["error"] = str(e)

@app.get("/api/game/status/{session_id}", response_model=GameStatusResponse)
async def game_status(session_id: str):
    try:
        if game_logic is None or session_id not in game_logic.sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        st = game_logic.get_session_status(session_id)
        progress = 50 if st["status"] == GameStatus.GENERATING_IMAGES else None
        message_map = {
            GameStatus.WAITING_FOR_TOPIC: "Waiting for topic",
            GameStatus.GENERATING_IMAGES: "Generating images",
            GameStatus.READY_FOR_DISPLAY: "Images ready",
            GameStatus.WAITING_FOR_GUESS: "Awaiting guess",
            GameStatus.ROOM_COMPLETED: "Room completed",
            GameStatus.GAME_COMPLETED: "Game completed",
            GameStatus.GAME_FAILED: "Game failed",
        }
        base_message = message_map.get(st["status"], "Unknown")
        sess = game_logic.sessions.get(session_id, {})
        if isinstance(sess, dict) and sess.get("error"):
            base_message += f" Error: {sess['error']}"
        return GameStatusResponse(
            session_id=session_id,
            status=st["status"],
            current_room=st["current_room"],
            message=base_message,
            progress_percentage=progress,
        )
    except HTTPException:
        raise
    except Exception as e:  # pragma: no cover
        logger.error(f"Status failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get status: {e}")

@app.get("/api/game/images/{session_id}", response_model=ImagesResponse)
async def images(session_id: str):
    try:
        if game_logic is None:
            raise HTTPException(status_code=500, detail="Game logic not initialized")
        imgs = game_logic.get_session_images(session_id)
        if imgs is None:
            raise HTTPException(status_code=404, detail="Session not found or images not ready")
        sess = game_logic.sessions.get(session_id, {})
        room_number = 1
        if isinstance(sess, dict):
            rc = sess.get("room_config")
            room_number = getattr(rc, "room_number", sess.get("current_room", 1)) if rc else sess.get("current_room", 1)
            sess["status"] = GameStatus.WAITING_FOR_GUESS
        return ImagesResponse(
            session_id=session_id,
            room_number=room_number,
            images=imgs,
            status=GameStatus.WAITING_FOR_GUESS,
            message="Images ready. Identify the spy.",
        )
    except HTTPException:
        raise
    except Exception as e:  # pragma: no cover
        logger.error(f"Get images failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get images: {e}")

@app.post("/api/game/guess", response_model=GuessResponse)
async def guess(req: GuessRequest):
    try:
        if game_logic is None:
            raise HTTPException(status_code=500, detail="Game logic not initialized")
        is_correct, spy_pos, new_status = game_logic.validate_guess(req.session_id, req.guessed_player)
        next_room = None
        if is_correct and new_status == GameStatus.ROOM_COMPLETED:
            nr = game_logic.advance_to_next_room(req.session_id)
            next_room = nr
        msg = (
            "Mission complete!" if new_status == GameStatus.GAME_COMPLETED else
            (f"Correct! Spy was player {spy_pos}. Advancing." if is_correct else f"Wrong! Spy was player {spy_pos}. Game over.")
        )
        return GuessResponse(
            success=True,
            correct_guess=is_correct,
            spy_position=spy_pos,
            status=new_status,
            message=msg,
            next_room=next_room,
        )
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:  # pragma: no cover
        logger.error(f"Guess failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process guess: {e}")

@app.get("/api/game/sessions")
async def sessions():
    if game_logic is None:
        return {"sessions": [], "count": 0, "error": "Game logic not initialized"}
    return {"sessions": list(game_logic.sessions.keys()), "count": len(game_logic.sessions)}

@app.get("/api/config")
async def api_config():
    return {
        "max_rooms": 3,
        "room_configs": {"1": {"players": 4}, "2": {"players": 5}, "3": {"players": 6}},
        "api_version": "1.0.0",
        "has_gemini_key": bool(os.getenv("GEMINI_API_KEY")),
    }

if __name__ == "__main__":  # pragma: no cover
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port, reload=True)
