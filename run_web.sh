#!/bin/bash

ROOT="$(cd "$(dirname "$0")" && pwd)"

echo ""
echo " ================================================"
echo "  GEX Indicator - Starting Web App"
echo " ================================================"
echo ""

# Start the FastAPI backend in the background
echo " [1/2] Starting API server on http://localhost:8001 ..."
cd "$ROOT" && uvicorn web.api:app --host 127.0.0.1 --port 8001 &
API_PID=$!

# Give uvicorn a moment to start before the frontend proxy connects
sleep 3

# Start the Vite dev server in the background
echo " [2/2] Starting frontend on http://localhost:5173 ..."
cd "$ROOT/web/frontend" && npm run dev &
FRONTEND_PID=$!

# Open browser after a short delay
sleep 4
echo ""
echo " Opening browser..."
open http://localhost:5173

echo ""
echo " ================================================"
echo "  Both servers are running."
echo "  Press Ctrl+C to stop both."
echo " ================================================"
echo ""

# Wait and clean up both processes on Ctrl+C
trap "echo ''; echo ' Shutting down...'; kill $API_PID $FRONTEND_PID 2>/dev/null; exit 0" INT
wait
