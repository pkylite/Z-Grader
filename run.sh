#!/bin/bash
# Z.Grader — One-command startup

set -e

echo "╔══════════════════════════════════════╗"
echo "║          Z.Grader v1.0               ║"
echo "║  AI Exam Grading for Cybersecurity   ║"
echo "╚══════════════════════════════════════╝"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install -q -r requirements.txt

# Create required directories
mkdir -p uploads results logs config hitl

# Check for OpenAI API key
if [ -z "$OPENAI_API_KEY" ]; then
    echo "⚠️  OPENAI_API_KEY not set. Set it with:"
    echo "   export OPENAI_API_KEY=sk-..."
    echo ""
fi

# Check for tshark (optional but recommended)
if ! command -v tshark &> /dev/null; then
    echo "⚠️  tshark not found. PCAP analysis will use scapy (slower)."
    echo "   Install with: sudo apt install tshark"
    echo ""
fi

echo "🚀 Starting Z.Grader on http://localhost:5000"
echo "   Press Ctrl+C to stop"
echo ""

python app.py