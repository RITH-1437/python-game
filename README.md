# Python Game

Small Python practice projects.

## 2048
A 2048 game with a terminal and a GUI version.

```bash
python play.py            # launcher
python terminal_2048.py   # terminal version
python gui_2048.py        # GUI version (pygame)
```

`game_engine.py` holds the shared board logic. High scores are saved locally to `save_data.json` (not committed).

## trading_tool
A crypto market analysis tool (Python + ccxt/pandas backend, Tailwind UI). See [`trading_tool/README.md`](trading_tool/README.md).

## Requirements

```bash
pip install pygame
```
