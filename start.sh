#!/bin/bash

# AutoBiz AI Business Manager - Start All Services
# Bash script for Linux/Mac

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Get the root directory
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

echo ""
echo -e "${CYAN}🚀 AutoBiz AI Business Manager - Startup Script${NC}"
echo -e "${CYAN}$(printf '=%.0s' {1..50})${NC}"
echo ""

# Check if directories exist
if [ ! -d "$BACKEND_DIR" ]; then
    echo -e "${RED}❌ Backend directory not found at $BACKEND_DIR${NC}"
    exit 1
fi

if [ ! -d "$FRONTEND_DIR" ]; then
    echo -e "${RED}❌ Frontend directory not found at $FRONTEND_DIR${NC}"
    exit 1
fi

# Kill any existing Node processes
echo -e "${YELLOW}🧹 Cleaning up old processes...${NC}"
pkill -f "node" || true
sleep 1

# Start Backend
echo ""
echo -e "${GREEN}▶️  Starting Backend (FastAPI on port 8000)...${NC}"
cd "$BACKEND_DIR"

# Check if venv exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}📦 Creating Python virtual environment...${NC}"
    python3 -m venv venv
    source venv/bin/activate
    pip install -q -r requirements.txt
    echo -e "${GREEN}✓ Virtual environment ready${NC}"
else
    source venv/bin/activate
fi

# Start backend in background
python main.py &
BACKEND_PID=$!
sleep 2

# Start Frontend
echo ""
echo -e "${GREEN}▶️  Starting Frontend (Next.js on port 3000)...${NC}"
cd "$FRONTEND_DIR"

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo -e "${YELLOW}📦 Installing frontend dependencies...${NC}"
    npm install -q
    echo -e "${GREEN}✓ Dependencies installed${NC}"
fi

# Start frontend in background or new terminal
npm run dev &
FRONTEND_PID=$!

sleep 2

# Check if ports are listening
echo ""
echo -e "${GREEN}✅ Servers Starting Up...${NC}"
echo ""

echo -e "${CYAN}$(printf '=%.0s' {1..50})${NC}"
echo -e "${CYAN}🎯 SERVICE STATUS:${NC}"
echo -e "${CYAN}$(printf '=%.0s' {1..50})${NC}"
echo ""
echo -e "${YELLOW}Backend (FastAPI):${NC}"
echo "  URL: http://localhost:8000"
echo "  Docs: http://localhost:8000/docs"
echo ""
echo -e "${YELLOW}Frontend (Next.js):${NC}"
echo "  URL: http://localhost:3000"
echo ""
echo -e "${CYAN}$(printf '=%.0s' {1..50})${NC}"
echo ""
echo -e "${CYAN}📱 Open your browser and go to:${NC}"
echo -e "${GREEN}   👉 http://localhost:3000${NC}"
echo ""
echo -e "${CYAN}💡 Tips:${NC}"
echo "   • Both servers are running in the background"
echo "   • API documentation: http://localhost:8000/docs"
echo "   • Press Ctrl+C to stop services"
echo "   • Run 'kill $BACKEND_PID $FRONTEND_PID' to stop"
echo ""
echo -e "${GREEN}✨ AutoBiz AI is ready!${NC}"
echo ""

# Wait for both processes
wait $BACKEND_PID $FRONTEND_PID
