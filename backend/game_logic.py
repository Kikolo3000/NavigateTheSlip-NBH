"""
Core game logic for Navigate the Slip.
Handles image generation, spy assignment, and game flow.
"""

import asyncio
import base64
import logging
import random
from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple

from .gemini_client import \
    gemini_client  # use multi-modal analysis for subsequent players
from google import genai
from google.genai import types
from .models import (AIResponse, GameStatus, ImageGenerationRequest,
                     PlayerImage, PromptContext, RoomConfig)
from PIL import Image
from .prompts import \
    describe_images_for_analysis  # still used elsewhere potentially
from .prompts import get_analysis_prompt  # legacy path (kept for fallback)
from .prompts import (DRAWING_STYLES, get_first_player_prompt,
                      get_generation_prompt)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GameLogic:
    def __init__(self, api_key: str):
        """Initialize game logic with Gemini API key."""
        self.client = genai.Client(api_key=api_key)
        self.sessions: Dict[str, Dict] = {}  # In-memory session storage for MVP
        logger.info("GameLogic initialized (hardened session management)")

    # ---------------------------
    # Internal safety utilities
    # ---------------------------
    def _ensure_session_dict(self, session_id: str) -> Dict[str, Any]:
        """Return a mutable session dict; if corruption (non-dict) detected, repair it.

        We have observed rare AttributeError reports where a RoomConfig instance
        appears where a session dict is expected ("'RoomConfig' object has no attribute 'get'").
        While direct assignment in this module should never do that, this guard
        repairs unexpected state so polling endpoints don't 500.
        """
        sess = self.sessions.get(session_id)
        if isinstance(sess, dict):
            return sess
        if sess is None:
            # Create fresh session skeleton
            self.sessions[session_id] = {"status": GameStatus.WAITING_FOR_TOPIC, "current_room": 1}
            logger.warning(f"Session {session_id} missing; recreated skeleton")
            return self.sessions[session_id]
        # Corruption detected; wrap preserved info if possible
        logger.error(f"Corrupted session object for {session_id}: type={type(sess)} value={sess}")
        repaired = {"status": getattr(sess, "status", GameStatus.GAME_FAILED), "current_room": 1}
        # Keep a reference so later logic still sees repaired dict
        self.sessions[session_id] = repaired
        return repaired

    def get_room_config(self, room_number: int) -> RoomConfig:
        """Get configuration for a specific room."""
        room_configs = {
            1: {"player_count": 4},  # 3 scientists + 1 spy
            2: {"player_count": 5},  # 4 scientists + 1 spy
            3: {"player_count": 6},  # 5 scientists + 1 spy
        }

        if room_number not in room_configs:
            raise ValueError(f"Invalid room number: {room_number}")

        config = room_configs[room_number]
        spy_position = self.assign_spy(config["player_count"])

        return RoomConfig(
            room_number=room_number,
            player_count=config["player_count"],
            spy_position=spy_position
        )

    def assign_spy(self, player_count: int) -> int:
        """Randomly assign spy position (1-indexed)."""
        return random.randint(1, player_count)

    def get_random_style(self) -> str:
        """Get a random drawing style for this room."""
        return random.choice(DRAWING_STYLES)

    async def generate_room_images(
        self,
        topic: str,
        room_number: int,
        session_id: str
    ) -> List[PlayerImage]:
        """
        Generate all images for a room before displaying any.
        Returns list of PlayerImage objects.
        """
        logger.info(f"Starting image generation for room {room_number}, session {session_id}")

        # Get room configuration
        room_config = self.get_room_config(room_number)
        style = self.get_random_style()

        # Store / update session data WITHOUT replacing the existing dict reference
        existing = self._ensure_session_dict(session_id)
        existing.update({
            "topic": topic,
            "room_config": room_config,
            "style": style,
            "status": GameStatus.GENERATING_IMAGES
        })

        images: List[PlayerImage] = []
        previous_images: List[str] = []  # raw base64 image strings
        previous_descriptions: List[str] = []  # textual one‑sentence summaries safe for spy consumption

        logger.info(f"Room config: {room_config.player_count} players, spy at position {room_config.spy_position}")

        # Generate images for each player
        for player_num in range(1, room_config.player_count + 1):
            is_spy = (player_num == room_config.spy_position)
            role_tag = 'SPY' if is_spy else 'SCIENTIST'
            logger.info(f"Generating image for player {player_num} ({role_tag})")

            image_data: Optional[str] = None
            description_for_chain: Optional[str] = None

            if player_num == 1:
                # First player: single-step generation using role-specific prompt
                image_data = await self._generate_first_player_image(topic, is_spy, style)
                # Provide a neutral, non‑topic‑revealing summary so spy can't steal exact topic later
                if is_spy:
                    description_for_chain = "Ambiguous everyday scene with broadly interpretable objects (spy attempt to blend)."
                else:
                    description_for_chain = "Metaphoric everyday depiction hinting at the secret topic without explicit objects or text."
            else:
                # MULTI-MODAL ANALYSIS PATH: give model the actual previous images.
                try:
                    # Only give topic text to scientists; spies receive empty topic string
                    analysis_text = await gemini_client.analyze_images(
                        images=previous_images,
                        topic=topic,
                        is_spy=is_spy,
                        previous_descriptions=previous_descriptions,
                        player_number=player_num,
                    )
                    analysis_text = (analysis_text or "").strip()
                    logger.info(f"Analysis (player {player_num} {role_tag}): {analysis_text[:140]}")

                    # Build generation prompt encouraging continuity
                    previous_context = ", ".join(previous_descriptions[-3:])  # last few descriptions for brevity
                    generation_prompt = get_generation_prompt(analysis_text, style, previous_context=previous_context)
                    image_resp = await self._call_image_api(generation_prompt)
                    if image_resp.success:
                        image_data = image_resp.content
                        description_for_chain = analysis_text
                    else:
                        logger.error(f"Image generation failed (player {player_num}): {image_resp.error}")
                except Exception as gen_err:
                    logger.error(f"Subsequent player pipeline failed (player {player_num}): {gen_err}")

            if not image_data:
                logger.error(f"Failed to generate image for player {player_num}")
                raise Exception(f"Image generation failed for player {player_num}")

            # Persist image
            player_image = PlayerImage(
                player_number=player_num,
                image_data=image_data,
                is_spy=is_spy
            )
            images.append(player_image)
            previous_images.append(image_data)

            # Store chain description (fallback to generic if missing)
            if not description_for_chain:
                description_for_chain = f"Illustration by player {player_num} continuing sequence with everyday metaphor."
            # Light sanitization: never leak actual topic words inside chain descriptions given to spy analysis later
            redacted = description_for_chain.replace(topic, "(topic)") if topic else description_for_chain
            previous_descriptions.append(redacted)

        # Update session status
        self.sessions[session_id]["status"] = GameStatus.READY_FOR_DISPLAY
        self.sessions[session_id]["images"] = images

        logger.info(f"Successfully generated {len(images)} images for room {room_number}")
        return images

    async def _generate_first_player_image(
        self,
        topic: str,
        is_spy: bool,
        style: str
    ) -> Optional[str]:
        """Generate image for the first player."""
        try:
            prompt = get_first_player_prompt(is_spy, topic, style)
            logger.info(f"First player prompt: {prompt[:100]}...")

            response = await self._call_image_api(prompt)
            if response.success:
                return response.content
            else:
                logger.error(f"First player image generation failed: {response.error}")
                return None

        except Exception as e:
            logger.error(f"Error generating first player image: {str(e)}")
            return None

    async def _generate_subsequent_player_image(
        self,
        topic: str,
        player_number: int,
        is_spy: bool,
        style: str,
        previous_descriptions: List[str]
    ) -> Optional[str]:
        """Generate image for subsequent players using two-step process."""
        try:
            # Step 1: Analyze previous images and get description
            analysis_prompt = get_analysis_prompt(
                player_number, is_spy, topic,
                describe_images_for_analysis(previous_descriptions)
            )

            logger.info(f"Analysis prompt for player {player_number}: {analysis_prompt[:100]}...")

            analysis_response = await self._call_text_api(analysis_prompt)
            if not analysis_response.success:
                logger.error(f"Analysis failed for player {player_number}: {analysis_response.error}")
                return None

            description = analysis_response.content.strip()
            logger.info(f"Generated description for player {player_number}: {description}")

            # Step 2: Generate image from description
            generation_prompt = get_generation_prompt(description, style)
            image_response = await self._call_image_api(generation_prompt)

            if image_response.success:
                return image_response.content
            else:
                logger.error(f"Image generation failed for player {player_number}: {image_response.error}")
                return None

        except Exception as e:
            logger.error(f"Error generating subsequent player image: {str(e)}")
            return None

    async def _call_text_api(self, prompt: str) -> AIResponse:
        """Call Gemini Flash for text generation."""
        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash-lite",
                contents=[prompt]
            )
            text_content = getattr(response, "text", None)
            if not text_content:
                logger.error("Text API returned no text content")
                return AIResponse(success=False, content="", error="Empty text response")
            return AIResponse(success=True, content=text_content)

        except Exception as e:
            logger.error(f"Text API call failed: {str(e)}")
            return AIResponse(
                success=False,
                content="",
                error=str(e)
            )

    async def _call_image_api(self, prompt: str) -> AIResponse:
        """Call Gemini Image (Nano Banana) for image generation."""
        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash-image-preview",
                contents=[prompt]
            )
            candidates = getattr(response, "candidates", []) or []
            if not candidates:
                return AIResponse(success=False, content="", error="No candidates in image response")
            first_candidate = candidates[0]
            content_obj = getattr(first_candidate, "content", None)
            parts = getattr(content_obj, "parts", []) if content_obj else []
            for part in parts:
                inline = getattr(part, "inline_data", None)
                data_field = getattr(inline, "data", None) if inline else None
                if data_field:
                    try:
                        image_data = base64.b64encode(data_field).decode('utf-8')
                        return AIResponse(success=True, content=image_data)
                    except Exception as enc_err:
                        logger.error(f"Failed to base64 encode image data: {enc_err}")
                        return AIResponse(success=False, content="", error=f"Encoding error: {enc_err}")

            return AIResponse(
                success=False,
                content="",
                error="No image data found in response"
            )

        except Exception as e:
            logger.error(f"Image API call failed: {str(e)}")
            return AIResponse(
                success=False,
                content="",
                error=str(e)
            )

    def validate_guess(self, session_id: str, guessed_player: int) -> Tuple[bool, int, GameStatus]:
        """
        Validate a player's guess about who the spy is.
        Returns (is_correct, actual_spy_position, new_game_status)
        """
        if session_id not in self.sessions:
            raise ValueError("Invalid session ID")

        session = self.sessions[session_id]
        room_config = session["room_config"]

        is_correct = (guessed_player == room_config.spy_position)

        if is_correct:
            # Correct guess - advance to next room or complete game
            if room_config.room_number < 3:
                new_status = GameStatus.ROOM_COMPLETED
            else:
                new_status = GameStatus.GAME_COMPLETED
        else:
            # Wrong guess - game over
            new_status = GameStatus.GAME_FAILED

        # Update session status
        session["status"] = new_status

        return is_correct, room_config.spy_position, new_status

    def get_session_status(self, session_id: str) -> Dict[str, Any]:
        """Get current session status."""
        if session_id not in self.sessions:
            raise ValueError("Invalid session ID")

        session = self._ensure_session_dict(session_id)

        # Defensive: sometimes user wants progress even while generating
        room_config = session.get("room_config")
        status = session.get("status", GameStatus.WAITING_FOR_TOPIC)
        current_room = getattr(room_config, "room_number", session.get("current_room", 1))
        return {
            "session_id": session_id,
            "status": status,
            "current_room": current_room,
            "topic": session.get("topic"),
            "player_count": getattr(room_config, "player_count", None),
            "spy_position": getattr(room_config, "spy_position", None)
        }

    def get_session_images(self, session_id: str) -> Optional[List[PlayerImage]]:
        """Get generated images for a session."""
        if session_id not in self.sessions:
            return None

        session = self.sessions[session_id]
        return session.get("images")

    def advance_to_next_room(self, session_id: str) -> Optional[int]:
        """Advance session to next room if possible."""
        if session_id not in self.sessions:
            return None

        session = self.sessions[session_id]
        room_config = session.get("room_config")
        current_room = getattr(room_config, "room_number", session.get("current_room", 1))

        if current_room < 3:
            next_room = current_room + 1
            # Reset session for next room
            session["status"] = GameStatus.WAITING_FOR_TOPIC
            if "images" in session:
                del session["images"]
            if "room_config" in session:
                del session["room_config"]
            # Track new current room explicitly
            session["current_room"] = next_room

            return next_room

        return None

    async def analyze_previous_images(self, images: List[str]) -> str:
        """
        Analyze a list of images and return a description.
        This is a simplified version - in production you'd want more sophisticated analysis.
        """
        if not images:
            return "No previous images to analyze."

        # For MVP, we'll return a generic description
        # In production, you'd use Gemini's vision capabilities here
        return f"Analysis of {len(images)} previous scientific illustrations showing related concepts and visual patterns."

# Helper functions for the API
async def create_game_logic(api_key: str) -> GameLogic:
    """Factory function to create GameLogic instance."""
    return GameLogic(api_key)

def calculate_estimated_time(player_count: int) -> int:
    """Calculate estimated time for image generation."""
    # First player: 1 API call (~3 seconds)
    # Subsequent players: 2 API calls each (~5 seconds each)
    first_player_time = 3
    subsequent_players_time = (player_count - 1) * 10

    # Add buffer time for processing
    buffer_time = 10

    return first_player_time + subsequent_players_time + buffer_time