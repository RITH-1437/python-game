"""
Professional Trading Tool
Main Application Entry Point
"""

import os
from server import app, initialize_components

if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "").lower() in ("1", "true")
    print("Starting Trading Signals Web Server...")
    print(f"Open http://{host}:{port} in your browser")
    initialize_components()
    app.run(debug=debug, host=host, port=port)
