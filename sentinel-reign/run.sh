#!/bin/bash
# SentinelReign Startup Script

echo "==================================="
echo "  SentinelReign Platform"
echo "  AI-Driven Technology Intelligence"
echo "==================================="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not installed."
    exit 1
fi

# Install dependencies if needed
if [ ! -f "venv/bin/activate" ]; then
    echo "Setting up virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate

echo "Installing dependencies..."
pip install -q -r requirements.txt

echo ""
echo "Starting SentinelReign server..."
echo "Access the platform at: http://localhost:8000"
echo "API Documentation: http://localhost:8000/api/docs"
echo ""

cd backend
python main.py
