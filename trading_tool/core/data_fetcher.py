"""
Optimized Market Data Fetcher
High-performance data fetching with caching
"""

import ccxt
import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import threading
import time
from functools import lru_cache

# Import config at module level
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import MARKET_CONFIG


class DataFetcher:
    """
    Optimized data fetcher with:
    - Connection pooling
    - Data caching
    - Error recovery
    - Rate limiting
    """

    def __init__(self, exchange_name: str = "binance", demo_mode: bool = False):
        """Initialize the data fetcher"""
        self.exchange_name = exchange_name
        self.exchange = None
        self.demo_mode = demo_mode
        self.last_update = None
        self._cache = {}
        self._cache_duration = 1  # seconds
        self._lock = threading.Lock()
        self._connection_attempted = False
        self._mock_data = {}
        self._reference_price_cache = {}
        self._last_price_source = "simulated"

        if not demo_mode:
            # Initialize exchange in background thread to not block GUI
            threading.Thread(target=self._initialize_exchange, daemon=True).start()
        else:
            print("DEMO MODE: Using simulated market data")

    def _initialize_exchange(self):
        """Initialize exchange with retry logic and fast timeout (runs in background)"""
        print(f"Connecting to {self.exchange_name}...")
        timeout = MARKET_CONFIG.get("connection_timeout", 3000)
        max_retries = 1 if not MARKET_CONFIG.get("enable_retry", False) else 3

        for attempt in range(max_retries):
            try:
                exchange_class = getattr(ccxt, self.exchange_name)
                self.exchange = exchange_class(
                    {
                        "enableRateLimit": True,
                        "rateLimit": 1200,
                        "options": {
                            "defaultType": "spot",
                            "adjustForTimeDifference": True,
                        },
                        "timeout": timeout,  # Fast timeout
                    }
                )
                print(f"Connected to {self.exchange_name}")
                self._connection_attempted = True
                return
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(1)
                else:
                    print(f"Cannot reach {self.exchange_name} - Using DEMO MODE")
                    self.exchange = None
                    self.demo_mode = True  # Auto-enable demo mode on failure
                    self._connection_attempted = True

    def fetch_ohlcv(
        self, symbol: str, timeframe: str = "1h", limit: int = 500
    ) -> Optional[pd.DataFrame]:
        """
        Fetch OHLCV data with caching

        Args:
            symbol: Trading pair (e.g., 'BTC/USDT')
            timeframe: Candle timeframe (1m, 5m, 15m, 1h, 4h, 1d)
            limit: Number of candles to fetch

        Returns:
            DataFrame with OHLCV data
        """
        # Check cache
        cache_key = f"{symbol}_{timeframe}_{limit}"
        with self._lock:
            if cache_key in self._cache:
                cache_data, cache_time = self._cache[cache_key]
                if (datetime.now() - cache_time).total_seconds() < self._cache_duration:
                    return cache_data.copy()

        # Demo mode - always return mock data
        if self.demo_mode or not self.exchange:
            return self._generate_mock_data(symbol, timeframe, limit)

        try:
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)

            if not ohlcv:
                return self._generate_mock_data(symbol, timeframe, limit)

            df = pd.DataFrame(
                ohlcv, columns=["timestamp", "open", "high", "low", "close", "volume"]
            )
            df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
            df.set_index("timestamp", inplace=True)

            # Update cache
            with self._lock:
                self._cache[cache_key] = (df.copy(), datetime.now())

            self.last_update = datetime.now()
            self._last_price_source = f"{self.exchange_name} live"
            return df
        except Exception as e:
            # Keep live mode on transient OHLCV errors; do not force mock drift.
            if self.demo_mode:
                return self._generate_mock_data(symbol, timeframe, limit)
            print(f"OHLCV fetch error for {symbol}: {type(e).__name__}")
            return None

    def fetch_latest_price(self, symbol: str) -> Optional[float]:
        """Fetch the latest price for a symbol"""
        if self.demo_mode or not self.exchange:
            # In demo mode, use same OHLCV snapshot path as signal endpoint
            df = self.fetch_ohlcv(symbol, "1h", 260)
            if df is not None and len(df) > 0:
                return float(df["close"].iloc[-1])
            return self._get_reference_price(symbol)

        # Fast direct Binance ticker for BTCUSDT
        if symbol == "BTC/USDT":
            try:
                resp = requests.get(
                    "https://api.binance.com/api/v3/ticker/price",
                    params={"symbol": "BTCUSDT"},
                    timeout=3,
                )
                resp.raise_for_status()
                data = resp.json()
                price = float(data.get("price"))
                if price > 0:
                    self._last_price_source = "binance live"
                    return price
            except Exception:
                pass

        try:
            ticker = self.exchange.fetch_ticker(symbol)
            last = ticker.get("last")
            if last is not None:
                self._last_price_source = "binance live"
                return float(last)
            return None
        except Exception:
            tv = self._fetch_tradingview_price(symbol)
            if tv and tv > 0:
                self._last_price_source = "TradingView reference"
                return float(tv)
            return None

    def _get_timeframe_seconds(self, timeframe: str) -> int:
        mapping = {
            "1m": 60,
            "5m": 300,
            "15m": 900,
            "1h": 3600,
            "4h": 14400,
            "1d": 86400,
        }
        return mapping.get(timeframe, 3600)

    def _get_timeframe_freq(self, timeframe: str) -> str:
        mapping = {
            "1m": "1min",
            "5m": "5min",
            "15m": "15min",
            "1h": "1h",
            "4h": "4h",
            "1d": "1D",
        }
        return mapping.get(timeframe, "1h")

    def _symbol_profile(self, symbol: str):
        if symbol == "XAU/USDT":
            return 4500.0, 0.0009, 9000.0
        if symbol == "XAG/USDT":
            return 49.0, 0.0018, 15000.0
        return 65000.0, 0.0018, 12000.0  # BTC/USDT default

    def _tv_symbol_candidates(self, symbol: str):
        if symbol == "XAU/USDT":
            # TradingView scanners often expose XAU under CFD, not Forex
            return [
                ("cfd", "TVC:GOLD"),
                ("cfd", "OANDA:XAUUSD"),
                ("forex", "OANDA:XAUUSD"),
            ]
        if symbol == "XAG/USDT":
            return [
                ("cfd", "TVC:SILVER"),
                ("cfd", "OANDA:XAGUSD"),
                ("forex", "OANDA:XAGUSD"),
            ]
        if symbol == "BTC/USDT":
            return [("crypto", "BINANCE:BTCUSDT")]
        return []

    def _tv_direct_quote(self, ticker: str) -> Optional[float]:
        # Fast quote endpoint used by TradingView pages.
        url = "https://symbol-search.tradingview.com/realtime_search/"
        params = {"text": ticker, "hl": "1", "exchange": "", "lang": "en"}
        try:
            resp = requests.get(url, params=params, timeout=2)
            resp.raise_for_status()
            data = resp.json()
            if isinstance(data, dict) and isinstance(data.get("symbols"), list):
                for item in data["symbols"]:
                    full = item.get("symbol")
                    if isinstance(full, str) and ticker.split(":")[-1] in full:
                        lp = item.get("last_price")
                        if lp is not None:
                            return float(lp)
        except Exception:
            return None
        return None

    def _fetch_tradingview_price(self, symbol: str) -> Optional[float]:
        for market, ticker in self._tv_symbol_candidates(symbol):
            # Try direct quote first
            direct = self._tv_direct_quote(ticker)
            if direct and direct > 0:
                return float(direct)

            url = f"https://scanner.tradingview.com/{market}/scan"
            payload = {
                "symbols": {"tickers": [ticker], "query": {"types": []}},
                "columns": ["close"],
            }

            try:
                resp = requests.post(url, json=payload, timeout=3)
                resp.raise_for_status()
                data = resp.json()
                if data.get("data"):
                    close_val = data["data"][0].get("d", [None])[0]
                    if close_val is not None:
                        return float(close_val)
            except Exception:
                continue
        return None

    def _get_reference_price(self, symbol: str) -> float:
        now = datetime.now()
        cached = self._reference_price_cache.get(symbol)
        if cached:
            price, ts = cached
            if (now - ts).total_seconds() < 1:
                return price

        fallback_price, _, _ = self._symbol_profile(symbol)
        tv_price = self._fetch_tradingview_price(symbol)
        if tv_price and tv_price > 0:
            self._last_price_source = "TradingView reference + simulated ticks"
            self._reference_price_cache[symbol] = (float(tv_price), now)
            return float(tv_price)

        # If TradingView temporarily fails, keep last known reference instead of
        # dropping back to static fallback (prevents wrong jumps).
        if cached:
            last_price, _ = cached
            self._last_price_source = "TradingView reference (cached) + simulated ticks"
            return float(last_price)

        self._last_price_source = "simulated"
        self._reference_price_cache[symbol] = (fallback_price, now)
        return float(fallback_price)

    def get_data_source_label(self) -> str:
        return self._last_price_source

    def _generate_mock_data(
        self, symbol: str, timeframe: str, limit: int = 500
    ) -> pd.DataFrame:
        """Generate stable symbol-aware mock OHLCV data for testing"""
        key = f"{symbol}_{timeframe}"
        now = datetime.now()
        freq = self._get_timeframe_freq(timeframe)
        step_seconds = self._get_timeframe_seconds(timeframe)
        fallback_base, volatility, base_volume = self._symbol_profile(symbol)
        base_price = self._get_reference_price(symbol)

        # Reset stale data if profile changed a lot (keeps current realistic levels)
        if key in self._mock_data and len(self._mock_data[key]) > 0:
            current_last = float(self._mock_data[key]["close"].iloc[-1])
            if (
                current_last <= 0
                or abs(current_last - base_price) / max(base_price, 1.0) > 0.2
            ):
                del self._mock_data[key]

        if key not in self._mock_data:
            dates = pd.date_range(end=now, periods=limit, freq=freq)
            close = [base_price]
            for _ in range(1, limit):
                move = np.random.normal(0, volatility)
                close.append(max(0.01, close[-1] * (1 + move)))

            close_arr = np.array(close)
            open_arr = np.concatenate(([close_arr[0]], close_arr[:-1]))
            high_arr = np.maximum(open_arr, close_arr) * (
                1 + np.abs(np.random.normal(0, volatility / 2, size=limit))
            )
            low_arr = np.minimum(open_arr, close_arr) * (
                1 - np.abs(np.random.normal(0, volatility / 2, size=limit))
            )
            volume_arr = np.abs(
                np.random.normal(base_volume, base_volume * 0.2, size=limit)
            )

            self._mock_data[key] = pd.DataFrame(
                {
                    "open": open_arr,
                    "high": high_arr,
                    "low": low_arr,
                    "close": close_arr,
                    "volume": volume_arr,
                },
                index=dates,
            )
        else:
            df = self._mock_data[key]
            reference_price = self._get_reference_price(symbol)
            last_ts = df.index[-1].to_pydatetime()
            candles_to_add = int(
                max(0, (now - last_ts).total_seconds()) // step_seconds
            )

            for _ in range(candles_to_add):
                prev_close = float(df["close"].iloc[-1])
                open_price = prev_close
                close_price = max(
                    0.01, open_price * (1 + np.random.normal(0, volatility))
                )
                high_price = max(open_price, close_price) * (
                    1 + abs(np.random.normal(0, volatility / 2))
                )
                low_price = min(open_price, close_price) * (
                    1 - abs(np.random.normal(0, volatility / 2))
                )
                volume = abs(np.random.normal(base_volume, base_volume * 0.2))
                last_ts = last_ts + timedelta(seconds=step_seconds)

                next_row = pd.DataFrame(
                    {
                        "open": [open_price],
                        "high": [high_price],
                        "low": [low_price],
                        "close": [close_price],
                        "volume": [volume],
                    },
                    index=[pd.Timestamp(last_ts)],
                )
                df = pd.concat([df, next_row])

            # Keep current candle moving between closes so chart/price feels responsive
            if candles_to_add == 0 and len(df) > 0:
                current_open = float(df["open"].iloc[-1])
                current_close = float(df["close"].iloc[-1])
                current_high = float(df["high"].iloc[-1])
                current_low = float(df["low"].iloc[-1])
                current_volume = float(df["volume"].iloc[-1])

                if "tradingview" in self._last_price_source.lower():
                    # Keep displayed price aligned with live TradingView reference
                    new_close = float(reference_price)
                else:
                    tick_move = np.random.normal(0, volatility / 6)
                    new_close = max(0.01, current_close * (1 + tick_move))
                new_high = max(current_high, current_open, new_close)
                new_low = min(current_low, current_open, new_close)
                new_volume = current_volume + abs(
                    np.random.normal(base_volume * 0.01, base_volume * 0.005)
                )

                df.iloc[-1, df.columns.get_loc("close")] = new_close
                df.iloc[-1, df.columns.get_loc("high")] = new_high
                df.iloc[-1, df.columns.get_loc("low")] = new_low
                df.iloc[-1, df.columns.get_loc("volume")] = new_volume

            # If a TV price is available, pin the latest close to it
            if len(df) > 0 and "tradingview" in self._last_price_source.lower():
                latest_open = float(df["open"].iloc[-1])
                latest_high = float(df["high"].iloc[-1])
                latest_low = float(df["low"].iloc[-1])
                latest_close = float(reference_price)
                df.iloc[-1, df.columns.get_loc("close")] = latest_close
                df.iloc[-1, df.columns.get_loc("high")] = max(
                    latest_high, latest_open, latest_close
                )
                df.iloc[-1, df.columns.get_loc("low")] = min(
                    latest_low, latest_open, latest_close
                )

            self._mock_data[key] = df.tail(limit)

        return self._mock_data[key].tail(limit).copy()

    def get_available_symbols(self) -> List[str]:
        """Get list of available trading symbols (non-blocking)"""
        default_symbols = ["XAU/USDT", "XAG/USDT", "BTC/USDT"]

        # Demo mode or no exchange - return mock symbols immediately
        if self.demo_mode or not self.exchange:
            return default_symbols

        # Try to load but don't block - return defaults on any issue
        try:
            # This might still hang even with timeout, so just return defaults in demo
            return default_symbols
        except Exception as e:
            print(f"Cannot load symbols: {type(e).__name__}")
            self.demo_mode = True
            return default_symbols


class LiveDataStream:
    """Streams live data updates"""

    def __init__(self, fetcher: DataFetcher, symbol: str, timeframe: str, callback):
        self.fetcher = fetcher
        self.symbol = symbol
        self.timeframe = timeframe
        self.callback = callback
        self.running = False
        self.thread = None

    def start(self):
        """Start the live data stream"""
        self.running = True
        self.thread = threading.Thread(target=self._stream_loop, daemon=True)
        self.thread.start()

    def stop(self):
        """Stop the live data stream"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)

    def _stream_loop(self):
        """Main streaming loop"""
        while self.running:
            try:
                data = self.fetcher.fetch_ohlcv(self.symbol, self.timeframe, limit=500)
                if data is not None and self.callback:
                    self.callback(data)
                time.sleep(5)  # Update every 5 seconds
            except Exception as e:
                print(f"Stream error: {e}")
                time.sleep(10)
