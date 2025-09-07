"""Simplified Gemini client for Navigate the Slip.

Uses unified google.genai SDK for multi-modal (image + text) analysis to produce
a one-sentence continuation description for the next player. Image generation
itself is handled elsewhere (game_logic _call_image_api)."""

import asyncio
import base64
import logging
import os
from typing import Any, Dict, List, Optional

from google import genai
from .prompts import describe_images_for_analysis, get_analysis_prompt

logger = logging.getLogger(__name__)

class GeminiError(Exception):
    pass

class GeminiClient:
    def __init__(self):
        # Lazy initialization: don't hard fail at import time so .env can load later.
        self.text_model_name = "gemini-2.5-flash-lite"
        self.client = None
        self._init_attempted = False

    def _ensure_client(self):
        if self.client is not None:
            return
        if self._init_attempted:
            return
        self._init_attempted = True
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            logger.warning("GEMINI_API_KEY not set yet; analysis will fall back until provided.")
            return
        try:
            self.client = genai.Client(api_key=api_key)
            logger.info("Gemini client initialized (lazy)")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {e}")
            self.client = None

    async def analyze_images(
        self,
        images: List[str],
        topic: str,
        is_spy: bool,
        previous_descriptions: Optional[List[str]] = None,
        player_number: int = 0,
    ) -> str:
        """Generate one-sentence continuation prompt considering prior images.

        Images are passed as inline_data parts. Spies receive blank topic string.
        """
        safe_topic = topic if not is_spy else ""
        prev_desc_block = describe_images_for_analysis(previous_descriptions or []) if previous_descriptions else "No prior descriptions."
        analysis_text = get_analysis_prompt(
            player_number or (len(previous_descriptions or []) + 1),
            is_spy,
            safe_topic,
            prev_desc_block,
        )

        # Ensure client; if unavailable, return graceful fallback sentence.
        self._ensure_client()
        if self.client is None:
            fallback = "Create a simple everyday scene that plausibly continues prior imagery without adding text."
            logger.warning("Returning fallback analysis due to missing Gemini client.")
            return fallback

        # Build a single content payload with ordered parts so multi-modal context is guaranteed.
        parts: List[Any] = [
            {"text": analysis_text}
        ]
        attached_count = 0
        for img in images:
            b64 = img.split(',')[1] if img.startswith('data:image') else img
            try:
                raw = base64.b64decode(b64)
            except Exception as dec_err:
                logger.warning(f"Skipping image decode failure: {dec_err}")
                continue
            parts.append({
                "inline_data": {"mime_type": "image/png", "data": raw}
            })
            attached_count += 1
        parts.append({"text": "Output exactly one concise sentence for the next illustration concept."})

        # API expects a list of parts or strings; provide parts directly.
        contents = parts
        logger.info(
            f"[Analysis] Player {player_number} ({'SPY' if is_spy else 'SCIENTIST'}) receiving {attached_count} prior images; topic_provided={'yes' if not is_spy else 'no'}"
        )

        def _call():
            if not self.client:
                return None
            return self.client.models.generate_content(
                model=self.text_model_name,
                contents=contents,
            )

        response = await asyncio.to_thread(_call)
        if response is None:
            return ' '.join("Fallback continuation scene with everyday objects".split())
        text = getattr(response, "text", "").strip()
        if not text:
            raise GeminiError("Empty analysis response")
        return ' '.join(text.split())[:500]

    async def test_connection(self) -> bool:
        self._ensure_client()
        if self.client is None:
            return False
        def _call():
            if not self.client:
                return None
            return self.client.models.generate_content(
                model=self.text_model_name,
                contents=["Say 'Hello' if you can hear me."],
            )
        resp = await asyncio.to_thread(_call)
        if resp is None:
            return False
        return "hello" in (getattr(resp, "text", "").lower())

gemini_client = GeminiClient()