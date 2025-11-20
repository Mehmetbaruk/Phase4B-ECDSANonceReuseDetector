#!/bin/bash
# Installation script for ECDSA Nonce Reuse Detector
# Linux/macOS

echo "===================================================================="
echo "ECDSA Nonce Reuse Detector - Installation"
echo "===================================================================="
echo ""

# Check Python installation
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

echo "[1/4] Python found"
python3 --version

# Create virtual environment
echo ""
echo "[2/4] Creating virtual environment..."
if [ -d "venv" ]; then
    echo "  Virtual environment already exists"
else
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to create virtual environment"
        exit 1
    fi
    echo "  ✓ Virtual environment created"
fi

# Activate and install dependencies
echo ""
echo "[3/4] Installing dependencies..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to install dependencies"
    exit 1
fi
echo "  ✓ Dependencies installed"

# Create directories
echo ""
echo "[4/4] Setting up directories..."
mkdir -p data/signatures data/test_data logs results
echo "  ✓ Directories created"

echo ""
echo "===================================================================="
echo "Installation Complete!"
echo "===================================================================="
echo ""
echo "To use the detector:"
echo "  1. Activate virtual environment: source venv/bin/activate"
echo "  2. Run detector: python src/main.py --start-block 2500000 --end-block 2510000"
echo ""
echo "For testing: ./run_test.sh"
echo ""
echo "===================================================================="
