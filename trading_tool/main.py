"""
Professional Trading Tool
Main Application Entry Point
"""

from server import app, initialize_components

if __name__ == "__main__":
    print("Starting Trading Signals Web Server...")
    print("Open http://localhost:5000 in your browser")
    initialize_components()
    app.run(debug=True, host="0.0.0.0", port=5000)
