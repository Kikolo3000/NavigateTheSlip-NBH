from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum
import uuid

class GameStatus(str, Enum):
    WAITING_FOR_TOPIC = "waiting_for_topic"
    GENERATING_IMAGES = "generating_images"
    READY_FOR_DISPLAY = "ready_for_display"
    WAITING_FOR_GUESS = "waiting_for_guess"
    ROOM_COMPLETED = "room_completed"
    GAME_COMPLETED = "game_completed"
    GAME_FAILED = "game_failed"

class RoomConfig(BaseModel):
    room_number: int
    player_count: int
    spy_position: int
    
class GameSession(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    topic: Optional[str] = None
    current_room: int = 1
    status: GameStatus = GameStatus.WAITING_FOR_TOPIC
    room_config: Optional[RoomConfig] = None
    created_at: str
    
class PlayerImage(BaseModel):
    player_number: int
    image_data: str  # Base64 encoded image
    is_spy: bool
    
class RoomImages(BaseModel):
    session_id: str
    room_number: int
    images: List[PlayerImage]
    spy_position: int

# Request Models
class StartGameRequest(BaseModel):
    pass  # No parameters needed for starting a game

class SubmitTopicRequest(BaseModel):
    session_id: str
    topic: str = Field(..., min_length=3, max_length=200, description="The secret topic for scientists")

class GuessRequest(BaseModel):
    session_id: str
    guessed_player: int = Field(..., ge=1, description="Player number of suspected spy (1-based)")

# Response Models
class StartGameResponse(BaseModel):
    session_id: str
    status: GameStatus
    message: str = "Game session created successfully"

class SubmitTopicResponse(BaseModel):
    success: bool
    status: GameStatus
    message: str
    room_number: int
    player_count: int
    estimated_time_seconds: int = Field(default=30, description="Estimated time for image generation")

class GameStatusResponse(BaseModel):
    session_id: str
    status: GameStatus
    current_room: int
    message: str
    progress_percentage: Optional[int] = None
    
class ImagesResponse(BaseModel):
    session_id: str
    room_number: int
    images: List[PlayerImage]
    status: GameStatus
    message: str

class GuessResponse(BaseModel):
    success: bool
    correct_guess: bool
    spy_position: int
    status: GameStatus  # Updated game status after guess
    message: str
    next_room: Optional[int] = None

# Error Models
class ErrorResponse(BaseModel):
    error: str
    detail: str
    session_id: Optional[str] = None

# Internal Models for Game Logic
class ImageGenerationRequest(BaseModel):
    player_number: int
    is_spy: bool
    topic: str
    style: str
    previous_images: List[str] = []  # Base64 encoded images from previous players
    
class PromptContext(BaseModel):
    topic: str
    player_number: int
    is_spy: bool
    style: str
    previous_images: List[str] = []
    analysis_text: Optional[str] = None  # Text analysis from Gemini Flash

class AIResponse(BaseModel):
    success: bool
    content: str
    error: Optional[str] = None