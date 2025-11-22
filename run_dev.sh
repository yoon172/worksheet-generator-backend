#!/bin/bash

# AI Worksheet Generator - Backend Development Server

echo "🚀 Starting AI Worksheet Generator Backend..."
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from .env.example..."
    cp .env.example .env
    echo "✅ .env file created. Please edit it and add your OPENAI_API_KEY"
    echo ""
fi

# Check if OpenAI API key is set
if grep -q "your_openai_api_key_here" .env; then
    echo "⚠️  WARNING: Please set your OPENAI_API_KEY in the .env file"
    echo ""
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
    echo ""
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install -q -r requirements.txt

echo ""
echo "✅ Backend setup complete!"
echo ""
echo "📚 API Documentation will be available at:"
echo "   http://localhost:8000/docs"
echo ""
echo "🔧 Starting development server..."
echo ""

# Run the server with increased body size limit (30MB)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --limit-max-requests 1000 --timeout-keep-alive 30

