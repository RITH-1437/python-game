"""
Configuration settings for the trading tool
"""

# Chart Settings
CHART_CONFIG = {
    "default_symbol": "BTC/USDT",
    "default_timeframe": "1h",
    "available_timeframes": ["1m", "5m", "15m", "1h", "4h", "1d"],
    "candle_limit": 500,
    "update_interval": 1000,  # milliseconds
}

# Signal Settings
SIGNAL_CONFIG = {
    # Trend indicators
    "ema_fast": 12,
    "ema_slow": 26,
    "sma_200": 200,
    # Momentum
    "rsi_period": 14,
    "rsi_overbought": 70,
    "rsi_oversold": 30,
    "rsi_neutral_zone": 10,  # Avoid signals in RSI 40-60 range
    # MACD
    "macd_fast": 12,
    "macd_slow": 26,
    "macd_signal": 9,
    # Volume filter
    "volume_threshold": 1.5,  # Minimum 1.5x average volume
    # ADX for trend strength
    "adx_period": 14,
    "adx_threshold": 25,  # Minimum ADX to confirm trend
    # Confirmation
    "min_signal_strength": 3,  # out of 5 (increased for accuracy)
    "candle_confirmation": True,
    "require_volume_confirmation": True,
    "lookback_candles": 3,  # Check last 3 candles for pattern
}

# Risk Management
RISK_CONFIG = {
    "default_risk_percent": 2.0,
    "default_tp_ratio": 2.0,  # 1:2 risk/reward
    "default_account_balance": 1000.0,
}

# Market Data
MARKET_CONFIG = {
    "exchange": "binance",
    "use_testnet": False,
    "data_source": "live",  # 'live' or 'mock'
    "connection_timeout": 10000,  # 10 seconds timeout
    "enable_retry": False,  # Disable retries to fail fast
}

# UI Theme - Modern Design
THEME = {
    # Base colors
    "background": "#0d1117",
    "background_secondary": "#161b22",
    "foreground": "#c9d1d9",
    "foreground_secondary": "#8b949e",
    # Accent colors
    "primary": "#58a6ff",
    "primary_hover": "#79c0ff",
    "success": "#3fb950",
    "danger": "#f85149",
    "warning": "#d29922",
    "info": "#1f6feb",
    # Chart colors
    "chart_bg": "#0d1117",
    "grid_color": "#21262d",
    "axis_color": "#30363d",
    # Trading colors
    "buy_color": "#2ea043",
    "buy_color_light": "#26a641",
    "sell_color": "#da3633",
    "sell_color_light": "#f85149",
    "tp_color": "#3fb950",
    "tp_color_alpha": "#3fb95033",
    "sl_color": "#f85149",
    "sl_color_alpha": "#f8514933",
    # UI elements
    "border_color": "#30363d",
    "hover_color": "#21262d",
    "button_bg": "#21262d",
    "button_hover": "#30363d",
    "input_bg": "#0d1117",
    "input_border": "#30363d",
    # Shadows and effects
    "shadow": "0px 4px 12px rgba(0, 0, 0, 0.4)",
    "border_radius": "8px",
    "border_radius_small": "6px",
}
