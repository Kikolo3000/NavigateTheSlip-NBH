"""
Prompt templates and configuration for the Navigate the Slip game.
These prompts are designed to create subtle but distinguishable patterns between scientists and spies.
"""

DRAWING_STYLES = [
    "minimal ink line sketch (not a diagram)",
    "soft watercolor vignette",
    "stylized children’s book illustration",
    "simple flat icon set style",
    "loose pastel chalk sketch",
    "retro poster illustration (limited palette)",
    "comic panel style (single frame)",
    "low-detail silhouette composition",
    "cut‑paper collage look",
    "marker storyboard style",
    "pencil concept art rough",
    "impressionistic color daubs",
    "whimsical surreal mashup",
    "Art Nouveau organic curves",
    "spray-paint street mural style"
]
SCIENTIST_FIRST_PROMPT = """Create an illustration related to the original topic (anchor concept): {topic}

Style: {style}

Primary principles:
- Anchor FIRST to the actual topic itself (objects, actions, settings, interactions) before considering abstractions.
- Favor everyday, observable, or scenario-based depiction over internal anatomy, lab equipment, molecules, or scientific schematics unless those are explicitly core to the topic wording.
- You may use metaphor, but keep one clear focal idea tied to the topic (e.g. for healthy eating: fruit bowl, hand reaching for fruit, lunchbox, market stand) rather than abstract physiology.
- Avoid drifting into generic “science” imagery (no digestive system, chemical glassware, neuron webs, DNA helices, unless directly named in topic).
- No text, letters, labels, arrows, or caption boxes.
- Make it visually readable at a glance—clean composition, one scene.
- Subtlety: People who know the topic should recognize the intent; outsiders should only get a hint.

Do NOT render medical cutaways or technical diagrams unless the topic literally demands it.
Return only the visual concept (no extra explanation)."""

# Template for the first player when they are a spy
SPY_FIRST_PROMPT = """Create an illustration that could plausibly fit an unknown topic.

Style: {style}

Guidelines (you do NOT know the real topic):
- Infer nothing specific—choose a broad everyday or neutral scene (e.g. table arrangement, abstract shapes around a central object, generic activity) that could flexibly relate to many themes.
- Avoid obvious scientific lab gear, anatomical diagrams, complex chemical structures, or specialty equipment (these can expose guessing).
- Avoid hyper-literal guessing of a likely health or science diagram—keep ambiguity.
- Include a focal object or small cluster (e.g. bowl, window, path, generic produce mix) that “could” connect to multiple concepts.
- No text, labels, arrows, or symbolic letters.
- Feel intentional but not sharply topic-specific.

Goal: Appear like a confident participant who already knows the topic while staying safely general."""

# Template for analyzing previous images (Gemini Flash - text generation)
ANALYSIS_PROMPT = """You are Player {player_number} in a chained illustration game.

{role_context}

Reference material (prior drawings):
{previous_images_description}

Instructions:
Produce EXACTLY ONE sentence describing a new illustration that:
1. First and foremost anchors to the original hidden topic (not just to prior drawings).
2. Adds a fresh facet or scenario (not a repeat pose or near-duplicate).
3. Avoids sliding into generic lab / anatomical / molecular imagery unless the topic truly demands it.
4. Avoids re-describing earlier images; instead extend, complement, or contrast.

If prior images drifted into overly technical visuals, gently pull back toward tangible, real‑world or symbolic surface-level representations.

{spy_instructions}

Output: ONE concise sentence only (no lists, no explanations)."""

# Context for scientists in the analysis prompt
SCIENTIST_ROLE_CONTEXT = """You are a legitimate participant who knows the secret topic: {topic}

Approach:
- Mentally restate the topic first (do NOT output it) to keep focus.
- Select an angle still clearly tied to the topic (object, action, setting, symbolic motif) not yet shown.
- Prefer concrete / observable or metaphorical surface scenes over internal scientific mechanisms unless explicitly core.
- Maintain subtlety: recognizable to insiders, ambiguous to outsiders."""

# Context for spies in the analysis prompt
SPY_ROLE_CONTEXT = """You are an infiltrator; you do NOT know the topic.

Approach:
- Observe style and general subject matter patterns only—do not speculate too specifically.
- Offer a broad, adaptable scene or object that could plausibly relate.
- Avoid introducing detailed technical specificity that could be wrong.
- Project calm confidence through coherent composition."""

# Additional instructions for spies in analysis
SPY_INSTRUCTIONS = """Spy guidance: Base continuation on broad recurring elements (shapes, tone, general objects). Keep semantic flexibility; ambiguity protects you. Avoid sudden scientific specificity unless every prior image already committed to it."""

# Instructions for scientists in analysis
SCIENTIST_INSTRUCTIONS = """Scientist guidance: Topic is "{topic}". Ensure the core tie is preserved (do NOT drift into unrelated generic science). Introduce a new angle: different action, object grouping, perspective, or symbolic reinforcement."""

# Template for generating images from analysis (Nano Banana - image generation)
GENERATION_PROMPT = """Create an illustration: {description}

Artistic style: {style}

Requirements:
- Visually distinct from (no near-duplication): {previous_context}
- DO NOT add text, letters, arrows, labels, UI, or caption areas
- Prefer surface / observable elements over anatomical cutaways unless required
- No default lab glassware or scientific instrumentation unless explicitly implied
- Clean focal composition, avoid clutter
- Consistent style application; no mixed rendering modes

Goal: Extend the sequence while keeping the original (hidden) topic concept dominant over incidental prior image drift."""
# Helper function to get a prompt for the first player
def get_first_player_prompt(is_spy: bool, topic: str, style: str) -> str:
    """Get the appropriate prompt for the first player based on their role."""
    if is_spy:
        return SPY_FIRST_PROMPT.format(style=style)
    else:
        return SCIENTIST_FIRST_PROMPT.format(topic=topic, style=style)

# Helper function to get analysis prompt for subsequent players
def get_analysis_prompt(player_number: int, is_spy: bool, topic: str, previous_images_description: str) -> str:
    """Get the analysis prompt for subsequent players."""
    if is_spy:
        role_context = SPY_ROLE_CONTEXT
        instructions = SPY_INSTRUCTIONS
    else:
        role_context = SCIENTIST_ROLE_CONTEXT.format(topic=topic)
        instructions = SCIENTIST_INSTRUCTIONS.format(topic=topic)

    return ANALYSIS_PROMPT.format(
        player_number=player_number,
        role_context=role_context,
        previous_images_description=previous_images_description,
        spy_instructions=instructions
    )

# Helper function to get generation prompt
def get_generation_prompt(description: str, style: str, previous_context: str = "") -> str:
    """Get the prompt for generating an image from a description."""
    return GENERATION_PROMPT.format(
        description=description,
        style=style,
        previous_context=previous_context if previous_context else "No previous illustrations to compare against"
    )

# Function to describe images for analysis
def describe_images_for_analysis(image_descriptions: list[str]) -> str:
    """Format image descriptions for the analysis prompt."""
    if not image_descriptions:
        return "No previous illustrations yet."

    descriptions = []
    for i, desc in enumerate(image_descriptions, 1):
        descriptions.append(f"Player {i}: {desc}")

    return "\n".join(descriptions)

# Topic validation and suggestions
VALID_TOPIC_EXAMPLES = [
    "Potassium helps muscle function",
    "Photosynthesis converts light to energy",
    "DNA carries genetic information",
    "Neurons transmit electrical signals",
    "Mitochondria produce cellular energy",
    "Enzymes speed up chemical reactions",
    "Gravity warps spacetime",
    "Evolution shapes species over time",
    "Atoms bond to form molecules",
    "Ecosystems maintain natural balance"
]

def validate_topic(topic: str) -> tuple[bool, str]:
    """Validate if a topic is suitable for the game."""
    if len(topic.strip()) < 3:
        return False, "Topic is too short. Please provide a concept."

    if len(topic.strip()) > 200:
        return False, "Topic is too long. Please keep it concise."

    # Basic checks for appropriate content
    inappropriate_words = ['offensive', 'inappropriate', 'explicit']  # Add more as needed
    if any(word in topic.lower() for word in inappropriate_words):
        return False, "Please choose an appropriate topic."

    return True, "Topic is valid."