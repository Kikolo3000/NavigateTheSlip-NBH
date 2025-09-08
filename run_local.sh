#!/usr/bin/env bash
set -euo pipefail

BLUE='\033[0;34m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  Navigate the Slip - Local Runner${NC}"
echo -e "${BLUE}========================================${NC}"
echo -e "Usage: ./run_local.sh [--install] [--port 8000] [--no-reload]\n"

DO_INSTALL=0
PORT=8000
RELOAD=1

while [[ $# -gt 0 ]]; do
    case "$1" in
        --install) DO_INSTALL=1; shift;;
        --no-reload) RELOAD=0; shift;;
        --port) PORT="$2"; shift 2;;
        --port=*) PORT="${1#*=}"; shift;;
        *) echo -e "${YELLOW}[WARN] Unknown arg: $1${NC}"; shift;;
    esac
done

command -v python3 >/dev/null 2>&1 || { echo -e "${RED}[ERROR] python3 not found${NC}"; exit 1; }
command -v pip3 >/dev/null 2>&1 || command -v pip >/dev/null 2>&1 || { echo -e "${RED}[ERROR] pip not found${NC}"; exit 1; }

PIP_CMD="pip3"; command -v pip3 >/dev/null 2>&1 || PIP_CMD="pip"

[[ -d backend ]] || { echo -e "${RED}[ERROR] backend directory missing${NC}"; exit 1; }

if [[ ! -f .env ]]; then
    echo -e "${YELLOW}[INFO] Creating .env template${NC}"
    cat > .env <<EOF
GEMINI_API_KEY=your_gemini_api_key_here
EOF
fi

export $(grep -v '^#' .env | xargs -d '\n' 2>/dev/null || true)
if [[ -z "${GEMINI_API_KEY:-}" || "${GEMINI_API_KEY}" == your_* ]]; then
    echo -e "${YELLOW}[WARN] GEMINI_API_KEY not set or placeholder (fallback behavior)${NC}"
else
    echo -e "${GREEN}[INFO] GEMINI_API_KEY loaded${NC}"
fi

if [[ ${DO_INSTALL} -eq 1 ]]; then
    if [[ ! -f backend/requirements.txt ]]; then
        echo -e "${YELLOW}[INFO] Creating minimal backend/requirements.txt${NC}"
        cat > backend/requirements.txt <<EOF
fastapi
uvicorn
pydantic
google-genai
python-multipart
python-dotenv
Pillow
httpx
EOF
    fi
    echo -e "${YELLOW}[INFO] Installing dependencies...${NC}"
    ${PIP_CMD} install -r backend/requirements.txt
fi

python3 -c "import fastapi,uvicorn,google.genai" 2>/dev/null || { echo -e "${RED}[ERROR] Missing deps. Run with --install${NC}"; exit 1; }

CMD=(python3 -m uvicorn backend.main:app --host 0.0.0.0 --port "${PORT}")
if [[ ${RELOAD} -eq 1 ]]; then CMD+=(--reload); fi
echo -e "${GREEN}[INFO] Starting server on http://localhost:${PORT} (reload=${RELOAD})${NC}"

"${CMD[@]}"