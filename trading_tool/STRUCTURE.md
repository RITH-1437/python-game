# 📁 PROJECT STRUCTURE

```
trading_tool/
│
├── 📄 main.py                    # Application entry point - Run this!
├── 📄 config.py                  # Configuration settings
├── 📄 requirements.txt           # Python dependencies
│
├── 📄 README.md                  # Full documentation
├── 📄 QUICKSTART.md              # Quick start guide (read this first!)
│
├── 🪟 setup.bat                  # Windows setup script
├── 🐧 setup.sh                   # Linux/Mac setup script
├── 🪟 run.bat                    # Windows run script
│
├── 📁 core/                      # Business logic
│   ├── __init__.py
│   ├── data_fetcher.py          # Fetches market data from APIs
│   ├── signal_engine.py         # Generates BUY/SELL signals
│   └── risk_manager.py          # Calculates position sizes & risk
│
└── 📁 gui/                       # User interface
    ├── __init__.py
    ├── main_window.py           # Main application window
    └── chart_widget.py          # Candlestick chart with indicators
```

## 🔍 File Descriptions

### Core Files

**`main.py`** (100 lines)
- Application entry point
- Initializes Qt application
- Launches main window

**`config.py`** (50 lines)
- All configuration settings
- Chart defaults, signal parameters
- Risk management defaults
- UI theme colors

**`requirements.txt`** (8 lines)
- Python package dependencies
- PyQt6, pandas, numpy, ccxt, etc.

### Core Logic (core/)

**`data_fetcher.py`** (~200 lines)
- `DataFetcher` class: Connects to Binance API
- `fetch_ohlcv()`: Gets candlestick data
- `LiveDataStream`: Real-time data updates
- Fallback to simulated data if API fails

**`signal_engine.py`** (~400 lines)
- `SignalEngine` class: Main signal generator
- Calculates all technical indicators (EMA, RSI, MACD, ATR)
- Detects market structure (trending vs sideways)
- Confirms signals with multiple criteria
- NO REPAINTING - signals only after candle close
- Returns: BUY/SELL/SIDEWAY with strength rating

**`risk_manager.py`** (~100 lines)
- `RiskManager` class: Position sizing
- `calculate_position_size()`: Based on account size & risk %
- `calculate_rr_ratio()`: Risk/reward calculation
- `validate_trade()`: Checks if trade meets criteria

### GUI Components (gui/)

**`main_window.py`** (~400 lines)
- `TradingApp` class: Main window
- Layout with chart + control panels
- Signal display panel
- Risk management controls
- Settings and activity log
- Handles all user interactions

**`chart_widget.py`** (~250 lines)
- `ChartWidget` class: Interactive charts
- Custom `CandlestickItem`: Draws candles
- Multiple sub-charts: Price, Volume, RSI
- Plots indicators: EMA, SMA
- Draws signals with TP/SL lines
- High-performance rendering

## 📊 Data Flow

```
User Opens App
     ↓
main.py initializes
     ↓
TradingApp window appears
     ↓
DataFetcher connects to Binance
     ↓
Fetch OHLCV data (500 candles)
     ↓
SignalEngine processes data
  ├─→ Calculate indicators
  ├─→ Detect trend
  ├─→ Confirm signals
  └─→ Calculate TP/SL
     ↓
ChartWidget displays
  ├─→ Candlesticks
  ├─→ Indicators
  ├─→ Signal markers
  └─→ TP/SL lines
     ↓
RiskManager validates signal
  ├─→ Calculate position size
  ├─→ Calculate risk amount
  └─→ Calculate potential profit
     ↓
Display signal in UI
     ↓
User makes trading decision
```

## 🎯 Key Classes

### DataFetcher
```python
fetcher = DataFetcher('binance')
df = fetcher.fetch_ohlcv('BTC/USDT', '1h', limit=500)
# Returns DataFrame with columns: open, high, low, close, volume
```

### SignalEngine
```python
engine = SignalEngine(SIGNAL_CONFIG)
df_with_signals = engine.generate_signals(df)
latest_signal = engine.get_latest_signal(df_with_signals)
# Returns: {'type': 'BUY', 'entry': 50000, 'tp': 51000, 'sl': 49500}
```

### RiskManager
```python
manager = RiskManager(account_balance=1000, risk_percent=2)
position = manager.calculate_position_size(entry=50000, sl=49500)
# Returns: {'position_size': 0.04, 'risk_amount': 20}
```

### ChartWidget
```python
chart = ChartWidget()
chart.update_chart(df_with_signals)
# Renders candlesticks, indicators, and signals
```

## 🔧 Customization Points

Want to modify the tool? Here's where to look:

**Change signal logic:**
→ Edit `core/signal_engine.py` - methods like `_get_trend_signal()`

**Add new indicators:**
→ Edit `core/signal_engine.py` - add to `_calculate_indicators()`

**Change chart appearance:**
→ Edit `config.py` - THEME dictionary
→ Edit `gui/chart_widget.py` - drawing code

**Add new data sources:**
→ Edit `core/data_fetcher.py` - add new exchange

**Modify risk rules:**
→ Edit `core/risk_manager.py` - validation logic

**Change UI layout:**
→ Edit `gui/main_window.py` - panel arrangement

## 📦 Dependencies

| Package | Purpose | Lines of Code Using It |
|---------|---------|----------------------|
| PyQt6 | GUI framework | ~400 |
| pyqtgraph | High-performance charts | ~200 |
| pandas | Data manipulation | ~300 |
| numpy | Numerical calculations | ~200 |
| ccxt | Exchange API | ~100 |

## 💡 Code Statistics

| File | Lines | Complexity |
|------|-------|-----------|
| signal_engine.py | ~400 | High |
| main_window.py | ~400 | Medium |
| chart_widget.py | ~250 | Medium |
| data_fetcher.py | ~200 | Low |
| risk_manager.py | ~100 | Low |
| main.py | ~100 | Low |
| config.py | ~50 | Low |
| **TOTAL** | **~1,500** | **Professional** |

## 🚀 Next Steps

1. **Read QUICKSTART.md** to run the app
2. **Read README.md** for full documentation
3. **Explore config.py** to customize settings
4. **Check signal_engine.py** to understand signal logic
5. **Modify and experiment!**

---

Built with ❤️ for traders by traders.
