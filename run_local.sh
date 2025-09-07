#!/bin/bash

# Navigate the Slip - Local Development Script
# This script starts the FastAPI backend and serves the frontend files

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  Navigate the Slip - Local Setup${NC}"
echo -e "${BLUE}========================================${NC}"

# Check if we're in the correct directory
if [ ! -f "specs.md" ] || [ ! -d "backend" ] || [ ! -d "frontend" ]; then
    echo -e "${RED}Error: Please run this script from the project root directory${NC}"
    echo -e "${RED}Expected files/directories: specs.md, backend/, frontend/${NC}"
    exit 1
fi

# Check for Python 3
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is required but not installed${NC}"
    echo -e "${RED}Please install Python 3.8 or later${NC}"
    exit 1
fi

# Check for pip
if ! command -v pip3 &> /dev/null && ! command -v pip &> /dev/null; then
    echo -e "${RED}Error: pip is required but not installed${NC}"
    echo -e "${RED}Please install pip for Python 3${NC}"
    exit 1
fi

# Use pip3 if available, otherwise pip
PIP_CMD="pip3"
if ! command -v pip3 &> /dev/null; then
    PIP_CMD="pip"
fi

# Check for required environment variables
echo -e "${YELLOW}Checking environment variables...${NC}"

if [ -f ".env" ]; then
    echo -e "${GREEN}Found .env file${NC}"
    # Source the .env file
    export $(grep -v '^#' .env | xargs)
else
    echo -e "${YELLOW}Warning: .env file not found${NC}"
    echo -e "${YELLOW}Creating sample .env file...${NC}"
    cat > .env << EOF
# Navigate the Slip Environment Variables
# Copy this file and fill in your actual API keys

GEMINI_API_KEY=your_gemini_api_key_here
SUPABASE_URL=your_supabase_url_here
SUPABASE_KEY=your_supabase_key_here
EOF
    echo -e "${YELLOW}Please edit .env file with your actual API keys${NC}"
fi

# Check required environment variables
MISSING_VARS=()

if [ -z "$GEMINI_API_KEY" ] || [ "$GEMINI_API_KEY" = "your_gemini_api_key_here" ]; then
    MISSING_VARS+=("GEMINI_API_KEY")
fi

if [ -z "$SUPABASE_URL" ] || [ "$SUPABASE_URL" = "your_supabase_url_here" ]; then
    MISSING_VARS+=("SUPABASE_URL")
fi

if [ -z "$SUPABASE_KEY" ] || [ "$SUPABASE_KEY" = "your_supabase_key_here" ]; then
    MISSING_VARS+=("SUPABASE_KEY")
fi

if [ ${#MISSING_VARS[@]} -ne 0 ]; then
    echo -e "${RED}Error: Missing required environment variables:${NC}"
    for var in "${MISSING_VARS[@]}"; do
        echo -e "${RED}  - $var${NC}"
    done
    echo -e "${RED}Please update your .env file with the correct values${NC}"
    exit 1
fi

echo -e "${GREEN}All environment variables are set${NC}"

# Check if backend requirements file exists
if [ ! -f "backend/requirements.txt" ]; then
    echo -e "${YELLOW}Creating backend/requirements.txt...${NC}"
    cat > backend/requirements.txt << EOF
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-dotenv==1.0.0
supabase==2.0.2
google-generativeai==0.3.2
python-multipart==0.0.6
pydantic==2.5.0
httpx==0.25.2
pytest==7.4.3
pytest-asyncio==0.21.1
requests==2.31.0
Pillow==10.1.0
EOF
fi

# Install backend dependencies
echo -e "${YELLOW}Installing backend dependencies...${NC}"
$PIP_CMD install -r backend/requirements.txt

# Create a simple HTML file if frontend is empty
if [ ! -f "frontend/index.html" ]; then
    echo -e "${YELLOW}Creating basic frontend files...${NC}"
    mkdir -p frontend
    cat > frontend/index.html << 'EOF'
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Navigate the Slip</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <div id="app">
        <h1>Navigate the Slip</h1>
        <p>Game frontend will be loaded here...</p>
        <div id="game-area">
            <!-- Game content will be dynamically loaded -->
        </div>
    </div>
    <script src="game.js"></script>
</body>
</html>
EOF

    cat > frontend/style.css << 'EOF'
body {
    margin: 0;
    padding: 20px;
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    min-height: 100vh;
}

#app {
    max-width: 1200px;
    margin: 0 auto;
    text-align: center;
}

h1 {
    font-size: 3rem;
    margin-bottom: 2rem;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
}

#game-area {
    background: rgba(255,255,255,0.1);
    border-radius: 15px;
    padding: 2rem;
    margin: 2rem 0;
    backdrop-filter: blur(10px);
}
EOF

    cat > frontend/game.js << 'EOF'
// Navigate the Slip - Frontend Game Logic

console.log('Navigate the Slip - Game Started');

// Basic game initialization
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM Content Loaded');
    initializeGame();
});

function initializeGame() {
    const gameArea = document.getElementById('game-area');
    gameArea.innerHTML = `
        <h2>Welcome to Navigate the Slip</h2>
        <p>The game backend is starting up...</p>
        <button onclick="testBackend()">Test Backend Connection</button>
    `;
}

async function testBackend() {
    try {
        const response = await fetch('/api/health');
        if (response.ok) {
            alert('Backend connection successful!');
        } else {
            alert('Backend responded but with an error');
        }
    } catch (error) {
        alert('Could not connect to backend: ' + error.message);
    }
}
EOF
fi

# Create a simple main.py if backend is empty
if [ ! -f "backend/main.py" ]; then
    echo -e "${YELLOW}Creating basic backend main.py...${NC}"
    cat > backend/main.py << 'EOF'
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = FastAPI(title="Navigate the Slip API", version="1.0.0")

# Mount static files (frontend)
app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/")
async def root():
    """Serve the main game page"""
    with open("frontend/index.html", "r") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content)

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "Navigate the Slip API is running",
        "version": "1.0.0"
    }

@app.get("/api/config")
async def get_config():
    """Get basic configuration (without sensitive data)"""
    return {
        "game_name": "Navigate the Slip",
        "has_gemini_key": bool(os.getenv("GEMINI_API_KEY")),
        "has_supabase_url": bool(os.getenv("SUPABASE_URL")),
        "has_supabase_key": bool(os.getenv("SUPABASE_KEY"))
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
EOF
fi

# Function to cleanup background processes
cleanup() {
    echo -e "\n${YELLOW}Shutting down servers...${NC}"
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null || true
    fi
    exit 0
}

# Set up signal handlers
trap cleanup SIGINT SIGTERM

# Start the backend server
echo -e "${YELLOW}Starting FastAPI backend server...${NC}"
cd backend
python3 -c "import uvicorn; uvicorn.main:app" --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
cd ..

# Wait a moment for the server to start
sleep 3

# Check if the backend started successfully
if ! kill -0 $BACKEND_PID 2>/dev/null; then
    echo -e "${RED}Error: Backend server failed to start${NC}"
    exit 1
fi

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  Servers are now running!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "${BLUE}Game URL:${NC} http://localhost:8000"
echo -e "${BLUE}API Health Check:${NC} http://localhost:8000/api/health"
echo -e "${BLUE}API Config:${NC} http://localhost:8000/api/config"
echo ""
echo -e "${YELLOW}Frontend files served from:${NC} ./frontend/"
echo -e "${YELLOW}Backend running from:${NC} ./backend/"
echo ""
echo -e "${GREEN}To access the game:${NC}"
echo -e "1. Open your web browser"
echo -e "2. Navigate to http://localhost:8000"
echo -e "3. Start playing Navigate the Slip!"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop all servers${NC}"

# Keep the script running
wait $BACKEND_PID