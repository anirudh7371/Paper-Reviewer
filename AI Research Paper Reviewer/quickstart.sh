#!/bin/bash

# Quickstart script for Research Paper Reviewer

set -e

echo "======================================"
echo "Research Paper Reviewer - Quickstart"
echo "======================================"
echo ""

# Check if Poetry is installed
if ! command -v poetry &> /dev/null; then
    echo "❌ Poetry not found. Installing Poetry..."
    curl -sSL https://install.python-poetry.org | python3 -
    export PATH="$HOME/.local/bin:$PATH"
fi

echo "✅ Poetry found"

# Check Python version
python_version=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
required_version="3.11"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Python 3.11+ required. Found: Python $python_version"
    exit 1
fi

echo "✅ Python version: $python_version"

# Setup environment file
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANT: You need to add your Google API Key to .env"
    echo "   Get your free API key from: https://makersuite.google.com/app/apikey"
    echo ""
    read -p "Press Enter to continue and edit .env file..."
    
    # Try to open in default editor
    if command -v nano &> /dev/null; then
        nano .env
    elif command -v vi &> /dev/null; then
        vi .env
    else
        echo "Please edit .env manually and add your GOOGLE_API_KEY"
    fi
else
    echo "✅ .env file exists"
fi

# Install dependencies
echo ""
echo "📦 Installing dependencies (this may take a few minutes)..."
poetry install

# Create necessary directories
echo ""
echo "📁 Creating data directories..."
mkdir -p chroma_db uploaded_papers

# Check if Google API key is set
source .env 2>/dev/null || true
if [ -z "$GOOGLE_API_KEY" ] || [ "$GOOGLE_API_KEY" == "your_google_api_key_here" ]; then
    echo ""
    echo "⚠️  WARNING: GOOGLE_API_KEY not set in .env file"
    echo "   The application will not work without it."
    echo "   Get your key from: https://makersuite.google.com/app/apikey"
    echo ""
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "======================================"
echo "Next Steps:"
echo "======================================"
echo ""
echo "1. Ensure GOOGLE_API_KEY is set in .env"
echo ""
echo "2. Start the application:"
echo "   poetry run uvicorn src.api.main:app --reload"
echo ""
echo "   Or use make:"
echo "   make run"
echo ""
echo "3. Access the API:"
echo "   - API: http://localhost:8000"
echo "   - Docs: http://localhost:8000/docs"
echo "   - Health: http://localhost:8000/health"
echo ""
echo "4. Run tests:"
echo "   make test"
echo ""
echo "======================================"
echo ""
echo "🚀 Happy paper reviewing!"
