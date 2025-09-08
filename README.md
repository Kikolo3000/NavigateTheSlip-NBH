# Navigate the Slip

You're about to play a cool AI-powered visual deduction game! In Navigate the Slip, you'll face off against AI agents in a thrilling game of deception through images. Here's how it works: You choose a secret topic—anything from "bananas are radioactive" to "coffee keeps you awake"—and watch as AI players create illustrations one by one. But there's a catch: one of them is a spy who doesn't know your topic!

The spy must fake their way through by analyzing everyone else's drawings, desperately trying to blend in. Meanwhile, legitimate players walk a dangerous line: revealing enough to prove they're real without giving the spy too much information. The result? A tense visual puzzle where every image could be genuine... or a clever fake.

You'll analyze subtle patterns across three increasingly difficult rooms. Is that vague drawing from someone being careful, or a clueless spy? Is that perfect illustration from a real player, or a spy who cracked the code? One wrong guess and it's game over.

Powered by Nano Banana's image generation, the game creates dynamic visual conversations with context-aware AI agents and consistent artistic styles—transforming image AI into an addictive deduction experience.

## How to Play

1. **Start the Game**: Enter a secret topic for the scientists (e.g., "Potassium helps muscle function")
2. **Watch the Drawings**: Each player creates a drawing based on the topic. Scientists know the topic, spies don't.
3. **Identify the Spy**: Analyze the drawings and select who you think is the spy
4. **Progress Through Rooms**: Clear all three rooms (4, 5, and 6 players) to win

## 🚀 Quick Start

### Prerequisites

- **Python 3.8+** ([Download](https://www.python.org/downloads/))
- **pip** (usually comes with Python)
- **Git** (optional, for cloning)

### Option 1: Run Locally (Recommended for Development)

#### Linux/macOS
```bash
chmod +x run_local.sh
# First time (install deps)
./run_local.sh --install
# Custom port / disable reload
./run_local.sh --port 8010 --no-reload
```

#### Windows
```batch
REM First time (installs dependencies)
run_local.bat --install
REM Custom port / disable reload
run_local.bat --port=8010 --no-reload
```

### Option 2: Manual Setup (Fallback)

1. **Install Dependencies**
   ```bash
   pip install -r backend/requirements.txt
   ```

2. **Set Up Environment Variables**
   Create a `.env` file in the project root:
   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key
   ```

3. **Start the Backend**
   ```bash
   cd backend
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

4. **Access the Game**
   Open your browser and go to: `http://localhost:8000`

## 🔧 Environment Setup

### Required Environment Variables

Only one key is required for the current in‑memory build:

| Variable | Description | Source |
|----------|-------------|--------|
| `GEMINI_API_KEY` | Google AI Gemini API key | [Google AI Studio](https://aistudio.google.com/app/apikey) |

### Getting API Keys

#### Google Gemini API Key
1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the generated key to your `.env` file

#### Persistence
Sessions and images live only in server memory. Restarting the process clears all sessions.

---

Created with ::love:: for the Kaggle Nano Banana Hackathon by Kike Gutierrez