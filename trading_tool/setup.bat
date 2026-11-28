@echo off
echo ========================================
echo  Professional Trading Tool - Setup
echo ========================================
echo.

echo Step 1: Installing Python dependencies...
pip install -r requirements.txt

echo.
echo Step 2: Checking installation...
python -c "import PyQt6; print('PyQt6: OK')"
python -c "import pandas; print('pandas: OK')"
python -c "import numpy; print('numpy: OK')"
python -c "import ccxt; print('ccxt: OK')"
python -c "import pyqtgraph; print('pyqtgraph: OK')"

echo.
echo ========================================
echo  Setup Complete!
echo ========================================
echo.
echo To run the application:
echo   python main.py
echo.
pause
