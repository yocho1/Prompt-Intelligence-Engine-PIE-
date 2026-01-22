#!/bin/bash
# Start both backend and frontend

echo "🚀 Starting Prompt Intelligence Engine Full Stack..."
echo ""

# Check if running on Windows (PowerShell)
if [[ "$OSTYPE" == "win32" || "$OSTYPE" == "msys" ]]; then
    echo "📝 For Windows, run these commands in separate terminals:"
    echo ""
    echo "Terminal 1 (Backend):"
    echo "  pip install -r api_requirements.txt"
    echo "  python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000"
    echo ""
    echo "Terminal 2 (Frontend):"
    echo "  cd frontend"
    echo "  npm install"
    echo "  npm run dev"
    exit 1
fi

# Start backend
echo "📦 Installing backend dependencies..."
pip install -r api_requirements.txt

echo "🔌 Starting FastAPI backend on port 8000..."
python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Wait for backend to start
sleep 2

# Start frontend
echo "🎨 Installing frontend dependencies..."
cd frontend || exit
npm install

echo "🚀 Starting Next.js frontend on port 3000..."
npm run dev &
FRONTEND_PID=$!

# Wait for interrupt
echo ""
echo "✅ Backend running on http://localhost:8000"
echo "✅ Frontend running on http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop both servers..."
wait
