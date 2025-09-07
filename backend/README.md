# Navigate the Slip - Backend

A FastAPI backend for the Navigate the Slip spy detection game using Google Gemini AI for image generation.

## Quick Start

1. **Install Dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Set Up Environment**
   ```bash
   # Copy environment template
   cp .env.example .env
   
   # Edit .env and add your Gemini API key
   # Get your API key from: https://ai.google.dev/
   ```

3. **Run Development Server**
   ```bash
   python main.py
   # or
   uvicorn main:app --reload --port 8000
   ```

4. **Test API**
   - API docs: http://localhost:8000/docs
   - Health check: http://localhost:8000/health

## API Endpoints

### Game Flow
1. `POST /api/game/start` - Create new game session
2. `POST /api/game/submit-topic` - Submit topic and start image generation
3. `GET /api/game/status/{session_id}` - Check generation progress
4. `GET /api/game/images/{session_id}` - Get generated images when ready
5. `POST /api/game/guess` - Submit spy guess

### Core Endpoints

#### Start Game
```bash
curl -X POST http://localhost:8000/api/game/start \
  -H "Content-Type: application/json" \
  -d '{}'
```

#### Submit Topic
```bash
curl -X POST http://localhost:8000/api/game/submit-topic \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "your_session_id",
    "topic": "Potassium helps muscle function"
  }'
```

#### Check Status
```bash
curl http://localhost:8000/api/game/status/your_session_id
```

#### Get Images
```bash
curl http://localhost:8000/api/game/images/your_session_id
```

#### Submit Guess
```bash
curl -X POST http://localhost:8000/api/game/guess \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "your_session_id",
    "guessed_player": 3
  }'
```

## Game Logic

### Room Configuration
- **Room 1**: 4 players (3 scientists + 1 spy)
- **Room 2**: 5 players (4 scientists + 1 spy)
- **Room 3**: 6 players (5 scientists + 1 spy)

### Image Generation Process
1. **First Player**: Direct prompt to Gemini Image API
2. **Subsequent Players**: 
   - Analyze previous images with Gemini Flash (text)
   - Generate new image based on analysis with Gemini Image API

### API Calls per Room
- **Room 1**: 7 API calls (1 + 6 for remaining players)
- **Room 2**: 9 API calls (1 + 8 for remaining players)
- **Room 3**: 11 API calls (1 + 10 for remaining players)

## Architecture

### Files Overview
- `main.py` - FastAPI application with all endpoints
- `models.py` - Pydantic models for request/response validation
- `game_logic.py` - Core game mechanics and AI integration
- `prompts.py` - AI prompt templates and drawing styles
- `requirements.txt` - Python dependencies

### Key Features
- **Async Operations**: Image generation runs in background
- **CORS Support**: Configured for frontend integration
- **Error Handling**: Comprehensive error responses
- **Session Management**: In-memory session storage (MVP)
- **Progress Tracking**: Status endpoints for real-time updates

## Environment Variables

Required:
- `GEMINI_API_KEY` - Your Google Gemini API key

Optional:
- `PORT` - Server port (default: 8000)
- `DEBUG` - Debug mode (default: True)
- `FRONTEND_URL` - Frontend URL for CORS

Removed:
- Supabase variables; this open-source edition uses in-memory storage only.

## Development

### Testing with curl
See the example curl commands above for testing each endpoint.

### Debugging
- Check logs in console output
- Visit `/docs` for interactive API documentation
- Use `/health` endpoint for system status

### Adding New Features
1. Add models to `models.py`
2. Implement logic in `game_logic.py`
3. Add endpoints to `main.py`
4. Update prompts in `prompts.py` if needed

## Deployment

### Railway (Recommended)
1. Connect your repository to Railway
2. Set environment variables in Railway dashboard
3. Deploy automatically on push

### Manual Deployment
```bash
# Install production server
pip install gunicorn

# Run production server
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## Known Limitations (MVP)

1. **In-Memory Storage**: Sessions are lost on server restart
2. **No Authentication**: Anyone can create/access sessions
3. **Basic Error Handling**: Some edge cases may not be covered
4. **Rate Limiting**: No API rate limiting implemented
5. **Image Caching**: No image caching for repeated requests

## Future Improvements

1. Add PostgreSQL/Supabase integration
2. Implement user authentication
3. Add session persistence
4. Implement proper image caching
5. Add comprehensive logging
6. Add rate limiting
7. Add image analysis for better game logic
8. Add multiplayer support