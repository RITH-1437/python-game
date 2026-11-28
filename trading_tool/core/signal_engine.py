"""
Enhanced Signal Generation Engine
Production-grade signal system with advanced filtering
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Tuple, List
from enum import Enum
from functools import lru_cache


class SignalType(Enum):
    """Signal types"""

    BUY = "BUY"
    SELL = "SELL"
    SIDEWAY = "SIDEWAY"
    NONE = "NONE"


class SignalStrength(Enum):
    """Signal strength levels"""

    WEAK = 1
    MEDIUM = 2
    STRONG = 3


class SignalEngine:
    """
    Production-grade signal generation engine
    Features:
    - Multi-indicator confirmation
    - Volume analysis
    - ADX trend strength filter
    - False signal reduction
    - Pattern recognition
    """

    def __init__(self, config: Dict):
        self.config = config
        self.last_signal = None
        self.last_signal_index = None
        self._cache_clear_counter = 0

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate trading signals with advanced filtering

        Args:
            df: DataFrame with OHLCV data

        Returns:
            DataFrame with added signal columns
        """
        if df is None or len(df) < 200:
            return df

        df = df.copy()

        # Calculate all indicators (optimized)
        df = self._calculate_indicators(df)

        # Volume analysis
        df["volume_ma"] = df["volume"].rolling(window=20).mean()
        df["volume_ratio"] = df["volume"] / df["volume_ma"]

        # Calculate ADX for trend strength
        df["adx"] = self._calculate_adx(df, self.config["adx_period"])

        # Detect market structure
        df["market_structure"] = self._detect_market_structure(df)

        # Generate component signals
        df["trend_signal"] = self._get_trend_signal(df)
        df["momentum_signal"] = self._get_momentum_signal(df)
        df["sr_signal"] = self._get_support_resistance_signal(df)
        df["volume_signal"] = self._get_volume_signal(df)
        df["pattern_signal"] = self._get_pattern_signal(df)

        # Combine signals with strict confirmation
        df["signal"], df["signal_strength"] = zip(
            *df.apply(lambda row: self._confirm_signal(row), axis=1)
        )

        # Calculate optimal TP/SL based on volatility
        df["entry_price"] = df.apply(
            lambda row: (
                row["close"] if row["signal"] not in ["NONE", "SIDEWAY"] else None
            ),
            axis=1,
        )
        df["tp_price"] = df.apply(lambda row: self._calculate_tp(row), axis=1)
        df["sl_price"] = df.apply(lambda row: self._calculate_sl(row), axis=1)

        return df

    def _calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all technical indicators (optimized)"""

        # Moving Averages
        df["ema_fast"] = (
            df["close"].ewm(span=self.config["ema_fast"], adjust=False).mean()
        )
        df["ema_slow"] = (
            df["close"].ewm(span=self.config["ema_slow"], adjust=False).mean()
        )
        df["sma_200"] = df["close"].rolling(window=self.config["sma_200"]).mean()

        # RSI
        df["rsi"] = self._calculate_rsi(df["close"], self.config["rsi_period"])

        # MACD
        df["macd"], df["macd_signal_line"], df["macd_hist"] = self._calculate_macd(
            df["close"],
            self.config["macd_fast"],
            self.config["macd_slow"],
            self.config["macd_signal"],
        )

        # ATR for volatility
        df["atr"] = self._calculate_atr(df, 14)

        # Bollinger Bands
        df["bb_middle"] = df["close"].rolling(window=20).mean()
        bb_std = df["close"].rolling(window=20).std()
        df["bb_upper"] = df["bb_middle"] + (2 * bb_std)
        df["bb_lower"] = df["bb_middle"] - (2 * bb_std)

        # Support/Resistance levels (optimized)
        df["resistance"] = df["high"].rolling(window=20, min_periods=1).max()
        df["support"] = df["low"].rolling(window=20, min_periods=1).min()

        return df

    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """Calculate RSI (optimized)"""
        delta = prices.diff()
        gain = delta.where(delta > 0, 0).rolling(window=period, min_periods=1).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period, min_periods=1).mean()

        rs = gain / loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))
        return rsi.fillna(50)

    def _calculate_macd(
        self, prices: pd.Series, fast: int, slow: int, signal: int
    ) -> Tuple:
        """Calculate MACD"""
        ema_fast = prices.ewm(span=fast, adjust=False).mean()
        ema_slow = prices.ewm(span=slow, adjust=False).mean()
        macd = ema_fast - ema_slow
        macd_signal = macd.ewm(span=signal, adjust=False).mean()
        macd_hist = macd - macd_signal
        return macd, macd_signal, macd_hist

    def _calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average True Range"""
        high_low = df["high"] - df["low"]
        high_close = abs(df["high"] - df["close"].shift())
        low_close = abs(df["low"] - df["close"].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)
        atr = true_range.rolling(window=period, min_periods=1).mean()
        return atr

    def _calculate_adx(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average Directional Index (ADX)"""
        high = df["high"]
        low = df["low"]
        close = df["close"]

        # Calculate +DM and -DM
        plus_dm = high.diff()
        minus_dm = -low.diff()

        plus_dm[plus_dm < 0] = 0
        minus_dm[minus_dm < 0] = 0

        # Calculate True Range
        tr = self._calculate_atr(df, period)

        # Calculate +DI and -DI
        plus_di = 100 * (plus_dm.ewm(span=period, adjust=False).mean() / tr)
        minus_di = 100 * (minus_dm.ewm(span=period, adjust=False).mean() / tr)

        # Calculate DX and ADX
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di).replace(0, np.nan)
        adx = dx.ewm(span=period, adjust=False).mean()

        return adx.fillna(0)

    def _detect_market_structure(self, df: pd.DataFrame) -> pd.Series:
        """
        Detect market structure using ADX
        Returns: 'TRENDING' or 'SIDEWAY'
        """
        if "adx" not in df.columns:
            return pd.Series(["SIDEWAY"] * len(df), index=df.index)

        # ADX > threshold = trending
        structure = df["adx"].apply(
            lambda x: "TRENDING" if x > self.config["adx_threshold"] else "SIDEWAY"
        )
        return structure

    def _get_trend_signal(self, df: pd.DataFrame) -> pd.Series:
        """Enhanced trend signal with multiple confirmations"""
        signals = []

        for i, (_, row) in enumerate(df.iterrows()):
            if pd.isna(row["sma_200"]):
                signals.append(0)
                continue

            score = 0

            # EMA crossover (strong signal)
            if row["ema_fast"] > row["ema_slow"]:
                score += 1.5
            elif row["ema_fast"] < row["ema_slow"]:
                score -= 1.5

            # Price vs 200 SMA (market bias)
            if row["close"] > row["sma_200"]:
                score += 1
            elif row["close"] < row["sma_200"]:
                score -= 1

            # EMA slope (momentum)
            if i > 0:
                prev_ema_fast = df.iloc[i - 1]["ema_fast"]
                if row["ema_fast"] > prev_ema_fast:
                    score += 0.5
                elif row["ema_fast"] < prev_ema_fast:
                    score -= 0.5

            signals.append(score)

        return pd.Series(signals, index=df.index)

    def _get_momentum_signal(self, df: pd.DataFrame) -> pd.Series:
        """Enhanced momentum signal with RSI and MACD"""
        signals = []

        for idx, row in df.iterrows():
            if pd.isna(row["rsi"]) or pd.isna(row["macd"]):
                signals.append(0)
                continue

            score = 0

            # RSI with enhanced zones
            if row["rsi"] < self.config["rsi_oversold"]:
                score += 2  # Strong buy signal
            elif row["rsi"] > self.config["rsi_overbought"]:
                score -= 2  # Strong sell signal
            elif 40 <= row["rsi"] <= 60:
                score = 0  # Neutral zone - no signal
            elif row["rsi"] < 45:
                score += 0.5
            elif row["rsi"] > 55:
                score -= 0.5

            # MACD with histogram
            if row["macd"] > row["macd_signal_line"] and row["macd_hist"] > 0:
                score += 1
            elif row["macd"] < row["macd_signal_line"] and row["macd_hist"] < 0:
                score -= 1

            signals.append(score)

        return pd.Series(signals, index=df.index)

    def _get_support_resistance_signal(self, df: pd.DataFrame) -> pd.Series:
        """Enhanced S/R signal with Bollinger Bands"""
        signals = []

        for idx, row in df.iterrows():
            if pd.isna(row["support"]) or pd.isna(row["resistance"]):
                signals.append(0)
                continue

            score = 0
            price = row["close"]

            # Bollinger Bands
            if "bb_lower" in row and "bb_upper" in row:
                if price <= row["bb_lower"]:
                    score += 1.5  # Oversold
                elif price >= row["bb_upper"]:
                    score -= 1.5  # Overbought

            # Support/Resistance proximity
            support_dist = abs(price - row["support"]) / price
            resistance_dist = abs(price - row["resistance"]) / price

            if support_dist < 0.01:  # Within 1% of support
                score += 1
            if resistance_dist < 0.01:  # Within 1% of resistance
                score -= 1

            signals.append(score)

        return pd.Series(signals, index=df.index)

    def _get_volume_signal(self, df: pd.DataFrame) -> pd.Series:
        """Volume confirmation signal"""
        signals = []

        for idx, row in df.iterrows():
            if "volume_ratio" not in row or pd.isna(row["volume_ratio"]):
                signals.append(0)
                continue

            # High volume = stronger signal
            if row["volume_ratio"] > self.config["volume_threshold"]:
                signals.append(1)
            else:
                signals.append(-0.5)  # Penalize low volume

        return pd.Series(signals, index=df.index)

    def _get_pattern_signal(self, df: pd.DataFrame) -> pd.Series:
        """Candlestick pattern recognition"""
        signals = []

        for i in range(len(df)):
            if i < self.config["lookback_candles"]:
                signals.append(0)
                continue

            score = 0
            current = df.iloc[i]
            prev = df.iloc[i - 1]

            # Bullish engulfing
            if (
                current["close"] > current["open"]
                and prev["close"] < prev["open"]
                and current["close"] > prev["open"]
                and current["open"] < prev["close"]
            ):
                score += 1

            # Bearish engulfing
            if (
                current["close"] < current["open"]
                and prev["close"] > prev["open"]
                and current["close"] < prev["open"]
                and current["open"] > prev["close"]
            ):
                score -= 1

            # Hammer / Shooting star
            body = abs(current["close"] - current["open"])
            total_range = current["high"] - current["low"]

            if total_range > 0:
                if (
                    current["close"] > current["open"]
                    and (current["close"] - current["low"]) > 2 * body
                ):
                    score += 0.5  # Hammer
                elif (
                    current["close"] < current["open"]
                    and (current["high"] - current["open"]) > 2 * body
                ):
                    score -= 0.5  # Shooting star

            signals.append(score)

        return pd.Series(signals, index=df.index)

    def _confirm_signal(self, row: pd.Series) -> Tuple[str, int]:
        """
        Strict signal confirmation with multiple filters
        """
        # Filter 1: Market must be trending
        if row["market_structure"] != "TRENDING":
            return ("SIDEWAY", 0)

        # Filter 2: ADX must confirm trend strength
        if row["adx"] < self.config["adx_threshold"]:
            return ("NONE", 0)

        # Calculate weighted score
        weights = {
            "trend_signal": 2.0,
            "momentum_signal": 1.5,
            "sr_signal": 1.0,
            "volume_signal": 1.0,
            "pattern_signal": 0.5,
        }

        total_score = sum(row[key] * weight for key, weight in weights.items())

        # Determine signal direction and strength
        if total_score >= 4:
            signal = "BUY"
            strength = min(int(abs(total_score) / 1.5), 3)
        elif total_score <= -4:
            signal = "SELL"
            strength = min(int(abs(total_score) / 1.5), 3)
        else:
            return ("NONE", 0)

        # Final filter: Signal strength must meet minimum
        if strength < self.config["min_signal_strength"]:
            return ("NONE", 0)

        # Volume confirmation (if required)
        if self.config.get("require_volume_confirmation", False):
            if row.get("volume_ratio", 0) < self.config["volume_threshold"]:
                return ("NONE", 0)

        return (signal, strength)

    def _calculate_tp(self, row: pd.Series) -> Optional[float]:
        """Calculate Take Profit with dynamic risk/reward"""
        if row["signal"] not in ["BUY", "SELL"] or pd.isna(row["atr"]):
            return None

        atr = row["atr"]
        entry = row["close"]

        # Dynamic TP based on trend strength
        adx_multiplier = 1 + (row.get("adx", 25) / 100)
        tp_distance = atr * 2.5 * adx_multiplier

        if row["signal"] == "BUY":
            tp = entry + tp_distance
        else:  # SELL
            tp = entry - tp_distance

        return round(tp, 2)

    def _calculate_sl(self, row: pd.Series) -> Optional[float]:
        """Calculate Stop Loss with ATR"""
        if row["signal"] not in ["BUY", "SELL"] or pd.isna(row["atr"]):
            return None

        atr = row["atr"]
        entry = row["close"]

        # Fixed SL distance (1.5 ATR)
        sl_distance = atr * 1.5

        if row["signal"] == "BUY":
            sl = entry - sl_distance
        else:  # SELL
            sl = entry + sl_distance

        return round(sl, 2)

    def get_latest_signal(self, df: pd.DataFrame) -> Optional[Dict]:
        """
        Get the latest confirmed signal (no repainting)
        Only returns signal from completed candles
        """
        if df is None or len(df) < 2:
            return None

        if "signal" not in df.columns:
            return None

        # Check the second-to-last candle (completed)
        last_completed = df.iloc[-2]

        if last_completed["signal"] not in ["BUY", "SELL"]:
            return None

        # Avoid duplicate signals
        if self.last_signal_index == last_completed.name:
            return None

        # New signal found
        self.last_signal_index = last_completed.name

        signal_dict = {
            "timestamp": last_completed.name,
            "type": last_completed["signal"],
            "strength": int(last_completed["signal_strength"]),
            "entry": float(last_completed["close"]),
            "tp": float(last_completed["tp_price"]),
            "sl": float(last_completed["sl_price"]),
            "rsi": float(last_completed["rsi"]),
            "macd": float(last_completed["macd"]),
            "adx": float(last_completed["adx"]),
            "volume_ratio": float(last_completed.get("volume_ratio", 1.0)),
        }

        return signal_dict
