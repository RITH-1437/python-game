#!/bin/bash

echo "========================================"
echo " Professional Trading Tool - Setup"
echo "========================================"
echo ""

echo "Step 1: Installing Python dependencies..."
pip3 install -r requirements.txt

echo ""
echo "Step 2: Checking installation..."
python3 -c "import PyQt6; print('PyQt6: OK')"
python3 -c "import pandas; print('pandas: OK')"
python3 -c "import numpy; print('numpy: OK')"
python3 -c "import ccxt; print('ccxt: OK')"
python3 -c "import pyqtgraph; print('pyqtgraph: OK')"

echo ""
echo "========================================"
echo " Setup Complete!"
echo "========================================"
echo ""
echo "To run the application:"
echo "  python3 main.py"
echo ""
