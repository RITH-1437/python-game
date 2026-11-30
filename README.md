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

### Web edition (play in the browser)

A browser version of 2048 lives at the repository root (`index.html`) — the same URL as this repo's GitHub Pages site, so `https://rith-1437.github.io/python-game/` opens the game directly:

```bash
npm run dev     # → http://localhost:5173/  (port 5173 by default)
npm start       # serve without rebuilding
npm run build   # regenerate assets/*.min.css + *.min.js
```

- Arrow keys / WASD, swipe on touch, or on-screen direction buttons
- Undo (up to 20 moves), new game, win + game-over overlays
- Best score and local leaderboard stored in `localStorage`
- Light / navy themes, solid colors only, responsive layout
- Source: `index.html`, `assets/styles.css`, `assets/app.js`. The page also works by opening `index.html` directly from disk.

## trading_tool
A crypto market analysis tool (Python + ccxt/pandas backend, Tailwind UI). See [`trading_tool/README.md`](trading_tool/README.md).

## Requirements

```bash
pip install pygame-ce rich
```
