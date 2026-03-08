#!/bin/bash
# Setup script for Voice AI Agent

set -e

echo "=== Voice AI Agent Setup ==="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.11"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "Error: Python 3.11+ required. Found: $python_version"
    exit 1
fi
echo "✓ Python $python_version"

# Check Redis
echo ""
echo "Checking Redis..."
if command -v redis-cli &> /dev/null; then
    echo "✓ Redis installed"
else
    echo "⚠ Redis not found. Install with:"
    echo "  macOS: brew install redis"
    echo "  Ubuntu: sudo apt-get install redis-server"
    echo "  Windows: Use Docker or WSL"
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
python3 -m venv venv
echo "✓ Virtual environment created"

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate || . venv/Scripts/activate
echo "✓ Virtual environment activated"

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✓ Dependencies installed"

# Create .env file
echo ""
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "✓ .env file created"
    echo ""
    echo "⚠ IMPORTANT: Edit .env and add your API keys:"
    echo "  - OPENAI_API_KEY"
    echo "  - DEEPGRAM_API_KEY"
    echo "  - ELEVENLABS_API_KEY"
else
    echo "✓ .env file already exists"
fi

# Create directories
echo ""
echo "Creating directories..."
mkdir -p logs
mkdir -p demo/sample_audio
mkdir -p tests/unit
mkdir -p tests/integration
echo "✓ Directories created"

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "1. Edit .env and add your API keys"
echo "2. Start Redis: redis-server"
echo "3. Run the server: python src/main.py"
echo "4. Run tests: pytest tests/"
echo ""
echo "For Docker deployment:"
echo "  docker-compose up --build"
