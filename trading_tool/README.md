# Professional Trading Tool

A modern desktop application for cryptocurrency trading with real-time charts, technical indicators, and intelligent signal generation.

![Trading Tool](screenshot.png)

## ✨ Features

### 📊 Advanced Charting
- Real-time candlestick charts with smooth updates
- Multiple timeframes: 1m, 5m, 15m, 1h, 4h, 1d
- Technical indicators: EMA, SMA, RSI, MACD, ATR
- Volume analysis
- Clean, modern dark theme

### 🎯 Intelligent Signal System
- **BUY/SELL/SIDEWAY** signal generation
- Multi-indicator confirmation (Trend + Momentum + Support/Resistance)
- **No repainting** - signals only confirmed after candle close
- Signal strength rating (⭐ to ⭐⭐⭐)
- Automatic TP/SL calculation based on ATR

### 💰 Risk Management
- Customizable risk percentage per trade
- Automatic position size calculation
- Risk/Reward ratio display
- Potential profit calculation
- Account balance tracking

### 📈 Market Data
- Live data from Binance (via CCXT)
- Support for multiple cryptocurrency pairs
- Fallback to simulated data for testing
- 5-second update interval

### 🎨 Professional UI
- Modern dark theme
- Resizable panels
- Real-time price ticker
- Activity log
- Signal notifications

## 🚀 Installation

### Prerequisites
- Python 3.9 or higher
- Windows/Linux/macOS

### Step 1: Install Python Dependencies

```bash
# Navigate to the project directory
cd D:\2026\Personal\games\trading_tool

# Install required packages
pip install -r requirements.txt
```

### Step 2: Install TA-Lib (Optional but Recommended)

**Windows:**
```bash
# Download TA-Lib wheel from:
# https://github.com/cgohlke/talib-build/releases
# Then install:
pip install TA_Lib‑0.4.28‑cp311‑cp311‑win_amd64.whl
```

**Linux/macOS:**
```bash
# Install system dependency
sudo apt-get install ta-lib  # Ubuntu/Debian
brew install ta-lib          # macOS

# Then install Python package
pip install ta-lib
```

**Note:** If TA-Lib installation fails, the app will use custom implementations.

### Step 3: Run the Application

```bash
python main.py
```

## 📖 Usage Guide

### Basic Usage

1. **Launch the application:**
   ```bash
   python main.py
   ```

2. **Select a trading pair** from the dropdown (e.g., BTC/USDT)

3. **Choose a timeframe** (1m, 5m, 15m, 1h, 4h, 1d)

4. **Configure risk settings:**
   - Set your account balance
   - Adjust risk percentage (default: 2%)

5. **Monitor the chart** for BUY/SELL signals

6. **Review signal details:**
   - Entry price
   - Take Profit (TP) level
   - Stop Loss (SL) level
   - Risk/Reward ratio
   - Position size

### Understanding Signals

#### Signal Types
- **🟢 BUY**: Long position recommended
- **🔴 SELL**: Short position recommended
- **⚪ SIDEWAY**: No clear trend, stay out

#### Signal Strength
- ⭐ **Weak**: Lower confidence, smaller position
- ⭐⭐ **Medium**: Moderate confidence
- ⭐⭐⭐ **Strong**: High confidence, full position

#### Signal Confirmation
Signals are generated only when:
1. **Trend is clear** (EMA alignment + price vs 200 SMA)
2. **Momentum confirms** (RSI + MACD agreement)
3. **Price near support/resistance**
4. **Market is not sideways**
5. **Candle has closed** (no repainting)

### Risk Management

The tool automatically calculates:
- **Position Size**: Based on your risk % and stop loss distance
- **Risk Amount**: Total $ at risk on the trade
- **Potential Profit**: Expected $ profit if TP is hit
- **R:R Ratio**: Risk/Reward ratio (aim for 1:2 or better)

Example:
```
Account Balance: $1,000
Risk per Trade: 2% ($20)
Entry: $50,000
Stop Loss: $49,500 (500 points)
Take Profit: $51,000 (1000 points)

→ Position Size: 0.04 BTC
→ Risk Amount: $20
→ Potential Profit: $40
→ R:R Ratio: 1:2 ✓
```

## 🔧 Configuration

Edit `config.py` to customize:

### Chart Settings
```python
CHART_CONFIG = {
    'default_symbol': 'BTC/USDT',
    'default_timeframe': '1h',
    'candle_limit': 500,
    'update_interval': 5000,  # milliseconds
}
```

### Signal Parameters
```python
SIGNAL_CONFIG = {
    'ema_fast': 12,
    'ema_slow': 26,
    'rsi_period': 14,
    'min_signal_strength': 2,  # Minimum 2-star signals
}
```

### Risk Defaults
```python
RISK_CONFIG = {
    'default_risk_percent': 2.0,
    'default_tp_ratio': 2.0,
    'default_account_balance': 1000.0,
}
```

## 🏗️ Architecture

```
trading_tool/
├── main.py                 # Application entry point
├── config.py              # Configuration settings
├── requirements.txt       # Python dependencies
├── core/                  # Core logic
│   ├── data_fetcher.py   # Market data API
│   ├── signal_engine.py  # Signal generation
│   └── risk_manager.py   # Risk calculations
└── gui/                   # User interface
    ├── main_window.py    # Main window
    └── chart_widget.py   # Chart component
```

## 🧪 Testing

### Test with Simulated Data
If you can't connect to Binance or want to test offline:

1. The app automatically falls back to simulated data
2. Simulated data mimics realistic price movements
3. Perfect for testing signal logic

### Backtesting (Future Feature)
Coming soon: Historical backtesting with win rate analysis

## 🛠️ Troubleshooting

### "Import Error: No module named 'ccxt'"
```bash
pip install ccxt
```

### "Failed to connect to binance"
- Check your internet connection
- The app will use simulated data if connection fails
- No API keys required for read-only data

### Chart not updating
- Click "🔄 Refresh" button
- Check the Activity Log for errors
- Verify your internet connection

### Signal not appearing
- Ensure market is trending (not sideways)
- Lower `min_signal_strength` in config.py
- Try a different timeframe

## 🎯 Trading Best Practices

1. **Never risk more than 2% per trade**
2. **Wait for 2-star or 3-star signals**
3. **Always use stop losses**
4. **Aim for R:R ratio of at least 1:2**
5. **Avoid trading in sideways markets**
6. **Confirm signals with multiple timeframes**
7. **Keep a trading journal**

## 🔮 Future Enhancements

- [ ] Multi-exchange support (MT5, ByBit, etc.)
- [ ] Sound alerts for new signals
- [ ] Email/SMS notifications
- [ ] Backtesting module with performance stats
- [ ] Trade history logging
- [ ] Portfolio tracking
- [ ] Custom indicator support
- [ ] Strategy builder
- [ ] Mobile companion app

## 📝 License

This project is for educational purposes only. Trading cryptocurrencies involves risk. Use at your own discretion.

## 🤝 Contributing

This is a personal project, but suggestions are welcome!

## ⚠️ Disclaimer

**IMPORTANT:** This tool is for educational and research purposes only. 

- **Not financial advice**: Signals are algorithmic and may not be accurate
- **Past performance ≠ future results**: No guarantee of profitability
- **Risk of loss**: Trading involves substantial risk of loss
- **Test first**: Use paper trading before risking real capital
- **Your responsibility**: You are solely responsible for your trading decisions

The developers are not responsible for any financial losses incurred.

## 📧 Support

For issues or questions:
1. Check the Activity Log in the app
2. Review this README
3. Check configuration settings
4. Test with simulated data

---

**Built with:** Python, PyQt6, pyqtgraph, CCXT, pandas, numpy

**Happy Trading! 📈**
