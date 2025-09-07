# Navigate the Slip

A web-based spy detection game using AI-generated images. Players must identify corporate spies by analyzing image patterns in a sci-fi setting involving time slip technology and potassium-powered devices.

## 🎮 Game Overview

In a top-secret research facility, scientists have developed Concentrated Potassium Flux Generators that create "time slip" fields. Corporate spies have infiltrated to steal The Primordial Seed. You must help identify the spies by analyzing their drawings and communication patterns.

### How to Play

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
# Clone or download the project
cd NavigateTheSlip

# Make the script executable
chmod +x run_local.sh

# Run the local server
./run_local.sh
```

#### Windows
```batch
# Navigate to the project directory
cd NavigateTheSlip

# Run the local server
run_local.bat
```

### Option 2: Manual Setup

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

| Variable | Description | Where to Get It |
|----------|-------------|-----------------|
| `GEMINI_API_KEY` | Google AI Gemini API key | [Google AI Studio](https://aistudio.google.com/app/apikey) |

### Getting API Keys

#### Google Gemini API Key
1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the generated key to your `.env` file

#### (Optional) Future Persistence
Currently the game uses in-memory session storage. A future version may document adding a database layer.

### Data Storage
Sessions and generated images are stored in memory for this open-source release (no external DB required). Restarting the server clears active sessions.

## 🧪 Testing

### Running the Test Suite

The project includes comprehensive API tests with mock responses:

```bash
# Run all tests
python test_api.py

# Or use pytest directly
python -m pytest test_api.py -v

# Run specific test categories
python -m pytest test_api.py::TestBasicEndpoints -v
python -m pytest test_api.py::TestGameFlow -v
```

### Test Features

- **Mock Gemini API**: Tests don't require actual API keys
- **Lightweight**: No external database dependency; purely in-memory state
- **Complete Game Flow**: Tests the entire game sequence
- **Error Handling**: Tests various failure scenarios
- **Performance Tests**: Concurrent request handling

### Manual Testing

1. **Health Check**: `http://localhost:8000/api/health`
2. **Config Check**: `http://localhost:8000/api/config`
3. **Frontend Test**: Click "Test Backend Connection" button

## 📁 Project Structure

```
NavigateTheSlip/
├── backend/
│   ├── __init__.py          # Python package marker
│   ├── main.py              # FastAPI application
│   ├── game_logic.py        # Core game mechanics
│   ├── prompts.py           # AI prompt templates
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── index.html           # Main game interface
│   ├── game.js              # Game logic and API calls
│   └── style.css            # Game styling
├── docs/                    # Documentation files
├── run_local.sh            # Linux/macOS startup script
├── run_local.bat           # Windows startup script
├── test_api.py             # API test suite
├── .env                    # Environment variables (create this)
└── README.md               # This file
```

## 🔄 API Endpoints

### Game Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/game/start` | Start a new game session |
| `POST` | `/api/game/submit-topic` | Submit the secret topic |
| `GET` | `/api/game/images/{session_id}` | Get generated images |
| `POST` | `/api/game/guess` | Submit spy guess |

### Utility Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/config` | Configuration status |
| `GET` | `/` | Main game page |

## 🐛 Troubleshooting

### Common Issues

#### "Module not found" errors
```bash
# Make sure you're in the project root directory
pwd
# Should show: .../NavigateTheSlip

# Install dependencies
pip install -r backend/requirements.txt
```

#### "Environment variable not set" errors
```bash
# Check your .env file exists and has the correct format
cat .env

# Example .env content:
GEMINI_API_KEY=AIzaSy...
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsIn...
```

#### Port 8000 already in use
```bash
# Find what's using port 8000
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Kill the process or use a different port
uvicorn main:app --port 8001
```

#### Images not generating
1. **Check API Key**: Verify your Gemini API key is valid
2. **Check Quotas**: Ensure you haven't exceeded API limits
3. **Check Network**: Verify internet connection
4. **Check Logs**: Look at console output for error messages

#### Session persistence issues
State resets after restart because no database layer is enabled. Implement a persistence backend if you need durability.

### Debug Mode

Run with additional debugging:

```bash
# Backend with debug logging
cd backend
PYTHONPATH=. uvicorn main:app --log-level debug --reload

# Frontend debugging
# Open browser dev tools (F12) and check console for errors
```

### Getting Help

1. **Check the logs**: Look at console output for error messages
2. **Test API endpoints**: Use the health check endpoint first
3. **Run tests**: The test suite can help identify issues
4. **Check environment**: Verify all required variables are set

## 🚀 Deployment

### Local Development
- Use the provided `run_local.sh` or `run_local.bat` scripts
- Backend runs on `http://localhost:8000`
- Frontend is served by FastAPI

### Production Deployment (Railway)
1. Create a Railway account
2. Connect your GitHub repository
3. Set environment variables in Railway dashboard
4. Deploy backend as Python service
5. Configure custom domain (optional)

### Environment-Specific Configurations

#### Development
- Debug mode enabled
- Hot reloading
- Detailed error messages
- Mock API responses (via test suite)

#### Production
- Debug mode disabled
- Error logging to external service
- Rate limiting enabled
- HTTPS enforced

## 📋 Dependencies

### Backend Dependencies
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `python-dotenv` - Environment variable loading
- `google-generativeai` - AI image generation
- `pytest` - Testing framework

### System Requirements
- Python 3.8 or later
- 2GB RAM minimum
- Internet connection (for AI APIs)
- Modern web browser

## 🎯 Game Mechanics

### Room Progression
- **Room 1**: 4 players (3 scientists + 1 spy)
- **Room 2**: 5 players (4 scientists + 1 spy)
- **Room 3**: 6 players (5 scientists + 1 spy)

### API Call Pattern
Each room requires `2n - 1` API calls (where n = number of players):
- **First player**: 1 call (direct image generation)
- **Subsequent players**: 2 calls each (analysis + image generation)

### Winning Conditions
- Correctly identify the spy in all three rooms
- Failure in any room requires restarting from Room 1

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Google Gemini AI for image generation
- Supabase for database services
- FastAPI for the excellent web framework