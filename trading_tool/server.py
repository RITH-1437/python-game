"""
Web Server for Trading Signals
Serves real-time signal data via REST API
"""

from flask import Flask, jsonify, request
import sys
import os
import threading
import time

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data_fetcher import DataFetcher
from core.signal_engine import SignalEngine
from core.risk_manager import RiskManager
from config import SIGNAL_CONFIG, RISK_CONFIG, MARKET_CONFIG

app = Flask(__name__)

# Global components
data_fetcher = None
signal_engine = None
risk_manager = None
current_symbol = MARKET_CONFIG.get("default_symbol", "BTC/USDT")
allowed_symbols = ["BTC/USDT", "XAU/USDT"]
_snapshot_cache = {}
_init_lock = threading.Lock()


def _ensure_initialized():
    """Initialize components lazily if server.py was imported by a WSGI runner."""
    if data_fetcher is None or signal_engine is None or risk_manager is None:
        with _init_lock:
            if data_fetcher is None or signal_engine is None or risk_manager is None:
                initialize_components()


def _get_symbol_df(symbol: str, timeframe: str = "1h", limit: int = 260):
    """Return a short-lived shared snapshot to keep price/signal aligned."""
    now = time.time()
    cached = _snapshot_cache.get(symbol)
    if cached:
        df, ts = cached
        if now - ts < 1.0:
            return df

    df = data_fetcher.fetch_ohlcv(symbol, timeframe, limit)
    _snapshot_cache[symbol] = (df, now)
    return df


def initialize_components():
    """Initialize trading components"""
    global data_fetcher, signal_engine, risk_manager

    demo_mode = MARKET_CONFIG.get("data_source", "live") == "mock"
    data_fetcher = DataFetcher(MARKET_CONFIG["exchange"], demo_mode=demo_mode)
    signal_engine = SignalEngine(SIGNAL_CONFIG)
    risk_manager = RiskManager(
        RISK_CONFIG["default_account_balance"], RISK_CONFIG["default_risk_percent"]
    )
    print("Trading components initialized")


@app.route("/api/signal")
def get_signal():
    """Get current trading signal"""
    try:
        _ensure_initialized()
        symbol = request.args.get("symbol", current_symbol)
        if symbol not in allowed_symbols:
            return jsonify({"error": "Invalid symbol"}), 400

        # Fetch latest data snapshot
        df = _get_symbol_df(symbol, "1h", 260)
        print(
            f"Fetched df for {symbol}: {df is not None}, len: {len(df) if df is not None else 0}"
        )
        if df is None or len(df) == 0:
            return jsonify(
                {
                    "signal": "NONE",
                    "entry": None,
                    "tp": None,
                    "sl": None,
                    "strength": 0,
                    "symbol": symbol,
                    "source": data_fetcher.get_data_source_label(),
                    "note": "Signal unavailable: market candles timeout",
                }
            )

        # Generate signals
        df_with_signals = signal_engine.generate_signals(df)
        signal = signal_engine.get_latest_signal(df_with_signals)

        if not signal:
            return jsonify(
                {
                    "signal": "NONE",
                    "entry": None,
                    "tp": None,
                    "sl": None,
                    "strength": 0,
                    "symbol": symbol,
                    "source": data_fetcher.get_data_source_label(),
                }
            )

        # Get risk management details
        validation = risk_manager.validate_trade(signal)

        return jsonify(
            {
                "signal": signal["type"],
                "entry": round(signal["entry"], 2),
                "tp": round(signal["tp"], 2),
                "sl": round(signal["sl"], 2),
                "strength": signal["strength"],
                "position_size": round(validation["position_size"], 4),
                "risk_amount": round(validation["risk_amount"], 2),
                "potential_profit": round(validation["potential_profit"], 2),
                "symbol": symbol,
                "source": data_fetcher.get_data_source_label(),
            }
        )

    except Exception as e:
        print(f"Error in /api/signal: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/price")
def get_price():
    """Get current price"""
    try:
        _ensure_initialized()
        symbol = request.args.get("symbol", current_symbol)
        if symbol not in allowed_symbols:
            return jsonify({"error": "Invalid symbol"}), 400

        latest_price = None

        # Prefer direct ticker in live mode for the most accurate current price.
        if data_fetcher.exchange and not data_fetcher.demo_mode:
            latest_price = data_fetcher.fetch_latest_price(symbol)

        # Fallback to last candle close snapshot.
        if latest_price is None:
            df = _get_symbol_df(symbol, "1h", 260)
            if df is not None and len(df) > 0:
                latest_price = float(df["close"].iloc[-1])

        # Last fallback (demo/reference path)
        if latest_price is None:
            latest_price = data_fetcher.fetch_latest_price(symbol)
        print(f"Fetched price for {symbol}: {latest_price}")
        if latest_price:
            return jsonify(
                {
                    "price": round(latest_price, 2),
                    "symbol": symbol,
                    "source": data_fetcher.get_data_source_label(),
                }
            )
        else:
            return jsonify({"error": "Price not available"}), 500
    except Exception as e:
        print(f"Error in /api/price: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/symbol", methods=["POST"])
def set_symbol():
    """Switch active symbol"""
    global current_symbol
    try:
        _ensure_initialized()
        payload = request.get_json(silent=True) or {}
        symbol = payload.get("symbol")

        if symbol not in allowed_symbols:
            return jsonify({"error": "Invalid symbol"}), 400

        current_symbol = symbol
        signal_engine.last_signal_index = None

        return jsonify({"symbol": current_symbol})
    except Exception as e:
        print(f"Error in /api/symbol: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/")
def index():
    """Serve the main page"""
    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Trading Signals</title>
    <link rel="stylesheet" href="/static/styles.css">
</head>
<body class="min-h-screen bg-slate-950 text-slate-100">
    <div class="pointer-events-none fixed inset-0 bg-gradient-to-b from-sky-950/20 via-slate-950 to-slate-950"></div>
    <div class="container relative mx-auto px-4 py-8 max-w-5xl">
        <div class="mb-6 rounded-2xl border border-slate-800 bg-slate-900/95 p-6 shadow-xl">
            <div class="flex items-start justify-between gap-4">
                <div>
                    <h1 class="text-3xl font-bold tracking-tight text-white">OPENCODE SIGNAL</h1>
                    <p class="mt-1 text-sm text-slate-400">Fast execution panel for BTC and GOLD signals</p>
                </div>
                <div class="rounded-full border border-emerald-700 bg-emerald-900/20 px-3 py-1.5 text-sm font-semibold text-emerald-300">
                    <div class="flex items-center gap-2">
                        <span id="status-dot" class="h-2.5 w-2.5 rounded-full bg-green-500"></span>
                        <span id="status-text">Live</span>
                    </div>
                </div>
            </div>
        </div>

        <div class="mb-6 rounded-2xl border border-slate-800 bg-slate-900/95 p-5 shadow-xl">
            <div class="mb-3 text-sm font-semibold text-slate-300">Choose Market</div>
            <div class="grid grid-cols-2 gap-3">
                <button id="symbol-btc" class="rounded-xl px-4 py-3 text-base font-semibold transition bg-emerald-900/40 text-emerald-300 border border-emerald-700 hover:border-emerald-500">BTC / USDT</button>
                <button id="symbol-gold" class="rounded-xl px-4 py-3 text-base font-semibold transition bg-slate-800 text-slate-200 border border-slate-700 hover:border-slate-500">GOLD / USDT</button>
            </div>
        </div>

        <div class="mb-6 rounded-2xl border border-slate-800 bg-slate-900/95 p-6 shadow-xl">
            <div class="text-sm text-slate-400">Current Price</div>
            <div id="price-display" class="mt-1 text-4xl font-bold text-sky-300 tracking-tight">Loading...</div>
            <div id="source-display" class="mt-2 text-sm text-slate-400">Source: Loading...</div>
        </div>

        <div class="rounded-2xl border border-slate-800 bg-slate-900/95 p-6 shadow-xl">
            <div class="mb-4 flex items-center justify-between">
                <h2 class="text-lg font-semibold text-slate-200">Trade Setup</h2>
                <span id="signal-type" class="rounded-lg px-3 py-1 text-sm font-bold bg-slate-800 text-slate-200">Loading...</span>
            </div>

            <div id="signal-display" class="grid grid-cols-1 gap-4 md:grid-cols-3">
                <div class="rounded-xl bg-slate-800 p-4 border border-slate-700/60">
                    <div class="text-xs uppercase tracking-wide text-slate-400">Entry</div>
                    <div id="entry-price" class="mt-1 text-2xl font-semibold text-slate-100">$--</div>
                </div>
                <div class="rounded-xl bg-emerald-900/20 p-4 border border-emerald-800/60">
                    <div class="text-xs uppercase tracking-wide text-emerald-300">Take Profit</div>
                    <div id="tp-price" class="mt-1 text-2xl font-semibold text-emerald-300">$--</div>
                </div>
                <div class="rounded-xl bg-rose-900/20 p-4 border border-rose-800/60">
                    <div class="text-xs uppercase tracking-wide text-rose-300">Stop Loss</div>
                    <div id="sl-price" class="mt-1 text-2xl font-semibold text-rose-300">$--</div>
                </div>
            </div>

            <div class="mt-4 rounded-xl bg-slate-800 p-3 text-sm text-slate-300 border border-slate-700/60">
                <div class="flex items-center justify-between">
                    <span class="font-semibold">Signal Quality</span>
                    <span id="signal-strength">Waiting for confirmation</span>
                </div>
                <div class="mt-2 h-2 w-full rounded-full bg-slate-700">
                    <div id="strength-fill" class="h-2 w-0 rounded-full bg-emerald-400"></div>
                </div>
                <div id="rr-display" class="mt-2 text-xs text-slate-400">Risk/Reward: --</div>
            </div>

            <div class="mt-4 rounded-xl bg-slate-800 p-3 text-sm text-slate-300 border border-slate-700/60">
                <div class="font-semibold mb-2">Terminal Feed</div>
                <pre id="terminal-feed" class="text-xs text-slate-300 overflow-auto max-h-44">Waiting for data...</pre>
                <div class="mt-3 flex items-center justify-between">
                    <button id="feed-prev" class="rounded-md border border-slate-600 px-2 py-1 text-xs text-slate-200">Prev</button>
                    <span id="feed-page" class="text-xs text-slate-400">Page 1/1</span>
                    <button id="feed-next" class="rounded-md border border-slate-600 px-2 py-1 text-xs text-slate-200">Next</button>
                </div>
            </div>
        </div>
    </div>

    <script src="/static/index.js"></script>
</body>
</html>
"""


if __name__ == "__main__":
    initialize_components()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "").lower() in ("1", "true")
    app.run(debug=debug, host=host, port=port)
