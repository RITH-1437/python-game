/* 2048 browser edition — port of games/game_engine.py. Plain JS, no build step. */
(() => {
  const SIZE = 4;
  const SAVE_KEY = 'rithhub-2048-save';
  const THEME_KEY = 'rithhub-game-theme';
  const $ = (s) => document.querySelector(s);

  const els = {
    board: $('#board'), cells: $('.board__cells'), tiles: $('#tiles'),
    score: $('#score'), best: $('#best'), moves: $('#moves'), delta: $('#score-delta'),
    undo: $('#undo'), newGame: $('#new-game'),
    overlay: $('#overlay'), overlayTitle: $('#overlay-title'), overlayText: $('#overlay-text'),
    keep: $('#overlay-keep'), overlayNew: $('#overlay-new'),
    leaderboard: $('#leaderboard'), submitForm: $('#submit-score'), playerName: $('#player-name'),
    theme: $('#theme-toggle'),
  };

  const loadSave = () => {
    try { return Object.assign({ best: 0, leaderboard: [] }, JSON.parse(localStorage.getItem(SAVE_KEY) || '{}')); }
    catch { return { best: 0, leaderboard: [] }; }
  };
  const save = (data) => { try { localStorage.setItem(SAVE_KEY, JSON.stringify(data)); } catch {} };

  let store = loadSave();
  let board, tiles, score, moves, won, keepGoing, gameOver, history, nextId, lastDelta;

  const emptyBoard = () => Array.from({ length: SIZE }, () => Array(SIZE).fill(null));
  const cloneBoard = () => board.map((row) => row.map((t) => (t ? { ...t } : null)));

  function snapshot() {
    history.push({ board: cloneBoard(), score, moves, won, keepGoing });
    if (history.length > 20) history.shift();
  }

  function spawnTile() {
    const empty = [];
    for (let r = 0; r < SIZE; r++) for (let c = 0; c < SIZE; c++) if (!board[r][c]) empty.push([r, c]);
    if (!empty.length) return;
    const [r, c] = empty[Math.floor(Math.random() * empty.length)];
    const tile = { id: nextId++, value: Math.random() < 0.1 ? 4 : 2, r, c, isNew: true, merged: false };
    board[r][c] = tile;
    tiles.set(tile.id, tile);
  }

  function initGame() {
    board = emptyBoard(); tiles = new Map(); score = 0; moves = 0; won = false;
    keepGoing = false; gameOver = false; history = []; nextId = 1; lastDelta = 0;
    spawnTile(); spawnTile();
    hideOverlay();
    els.submitForm.hidden = true;
    render(true);
  }

  function linesFor(dir) {
    const lines = [];
    for (let i = 0; i < SIZE; i++) {
      const line = [];
      for (let j = 0; j < SIZE; j++) {
        if (dir === 'left') line.push([i, j]);
        else if (dir === 'right') line.push([i, SIZE - 1 - j]);
        else if (dir === 'up') line.push([j, i]);
        else line.push([SIZE - 1 - j, i]);
      }
      lines.push(line);
    }
    return lines;
  }

  function move(dir) {
    if (gameOver) return;
    if (won && !keepGoing) return;

    const before = board.map((row) => row.map((t) => t?.value || 0));
    snapshot();
    let gained = 0;
    const removed = new Set();

    for (const line of linesFor(dir)) {
      const current = line.map(([r, c]) => board[r][c]).filter(Boolean);
      const result = [];
      for (const tile of current) {
        tile.isNew = false; tile.merged = false; tile.mergedThisMove = false;
        const prev = result[result.length - 1];
        if (prev && prev.value === tile.value && !prev.mergedThisMove) {
          prev.value *= 2;
          prev.merged = true;
          prev.mergedThisMove = true;
          gained += prev.value;
          removed.add(tile.id);
          if (prev.value === 2048 && !keepGoing) won = true;
        } else {
          result.push(tile);
        }
      }
      line.forEach(([r, c]) => { board[r][c] = null; });
      result.forEach((tile, i) => {
        const [r, c] = line[i];
        tile.r = r; tile.c = c;
        board[r][c] = tile;
      });
    }

    const after = board.map((row) => row.map((t) => t?.value || 0));
    const changed = before.some((row, r) => row.some((v, c) => v !== after[r][c]));
    if (!changed) { history.pop(); return; }

    removed.forEach((id) => { tiles.delete(id); });
    score += gained; moves++; lastDelta = gained;
    if (score > store.best) { store.best = score; save(store); }

    spawnTile();
    checkGameOver();
    render(false);
    if (won && !keepGoing) showOverlay('You win!', 'You reached 2048. Keep going or start a new game.', true);
    else if (gameOver) showOverlay('Game over', `Final score: ${score}. Save it to the board!`, false);
  }

  function checkGameOver() {
    for (let r = 0; r < SIZE; r++) for (let c = 0; c < SIZE; c++) {
      if (!board[r][c]) return;
      if (c + 1 < SIZE && board[r][c].value === board[r][c + 1].value) return;
      if (r + 1 < SIZE && board[r][c].value === board[r + 1][c].value) return;
    }
    gameOver = true;
  }

  function render(fresh) {
    els.score.textContent = score;
    els.best.textContent = store.best;
    els.moves.textContent = moves;
    els.undo.disabled = !history.length;

    if (fresh) {
      els.cells.innerHTML = Array.from({ length: SIZE * SIZE }, () => '<div class="board__cell"></div>').join('');
      els.tiles.innerHTML = '';
    }

    const seen = new Set();
    for (const row of board) for (const tile of row) {
      if (!tile) continue;
      seen.add(tile.id);
      let el = els.tiles.querySelector(`[data-id="${tile.id}"]`);
      if (!el) {
        el = document.createElement('div');
        el.className = 'tile tile--new';
        el.dataset.id = tile.id;
        els.tiles.appendChild(el);
      } else if (tile.isNew) {
        el.classList.remove('tile--new');
        void el.offsetWidth;
        el.classList.add('tile--new');
      }
      el.dataset.v = tile.value;
      el.textContent = tile.value;
      el.style.setProperty('--x', tile.c);
      el.style.setProperty('--y', tile.r);
      if (tile.merged) {
        el.classList.remove('tile--merged');
        void el.offsetWidth;
        el.classList.add('tile--merged');
      } else el.classList.remove('tile--merged');
    }
    els.tiles.querySelectorAll('.tile').forEach((el) => { if (!seen.has(+el.dataset.id)) el.remove(); });

    if (lastDelta > 0) {
      els.delta.textContent = `+${lastDelta}`;
      els.delta.classList.remove('is-visible');
      void els.delta.offsetWidth;
      els.delta.classList.add('is-visible');
      lastDelta = 0;
    }
    renderLeaderboard();
  }

  function renderLeaderboard() {
    const entries = store.leaderboard.slice(0, 8);
    els.leaderboard.innerHTML = entries.length
      ? entries.map((e) => `<li><span>${escapeHTML(e.name || 'Player')}</span><small>${e.moves || 0} moves</small><b>${e.score}</b></li>`).join('')
      : '<li class="leaderboard__empty">No scores yet — be the first!</li>';
  }

  const escapeHTML = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  function showOverlay(title, text, canContinue) {
    els.overlayTitle.textContent = title;
    els.overlayText.textContent = text;
    els.keep.hidden = !canContinue;
    els.overlay.hidden = false;
    els.submitForm.hidden = !(score > 0);
  }
  const hideOverlay = () => { els.overlay.hidden = true; };

  function undo() {
    const snap = history.pop();
    if (!snap) return;
    board = snap.board; score = snap.score; moves = snap.moves;
    won = snap.won; keepGoing = snap.keepGoing; gameOver = false;
    tiles = new Map();
    for (const row of board) for (const t of row) if (t) tiles.set(t.id, t);
    hideOverlay();
    els.submitForm.hidden = true;
    render(false);
  }

  // ── Theme ────────────────────────────────────────────────────────────────────
  const currentTheme = () => document.documentElement.dataset.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'navy' : 'light');
  function applyThemeIcon() {
    els.theme.setAttribute('aria-label', currentTheme() === 'light' ? 'Switch to navy mode' : 'Switch to light mode');
  }
  els.theme.addEventListener('click', () => {
    const next = currentTheme() === 'light' ? 'navy' : 'light';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem(THEME_KEY, next); } catch {}
    applyThemeIcon();
  });

  // ── Input ────────────────────────────────────────────────────────────────────
  const KEYS = {
    ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down',
    a: 'left', d: 'right', w: 'up', s: 'down',
  };
  document.addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (/input|textarea|select/i.test(document.activeElement?.tagName)) return;
    const dir = KEYS[e.key] || KEYS[e.key.toLowerCase?.()];
    if (dir) { e.preventDefault(); move(dir); }
    if (e.key === 'u' || e.key === 'U') undo();
    if (e.key === 'n' || e.key === 'N') initGame();
  });
  document.querySelectorAll('.pad__btn').forEach((b) => b.addEventListener('click', () => move(b.dataset.dir)));
  els.undo.addEventListener('click', undo);
  els.newGame.addEventListener('click', initGame);
  els.overlayNew.addEventListener('click', initGame);
  els.keep.addEventListener('click', () => { keepGoing = true; won = false; hideOverlay(); });
  els.submitForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const name = els.playerName.value.trim() || 'Player';
    store.leaderboard.push({ name, score, moves });
    store.leaderboard.sort((a, b) => b.score - a.score);
    store.leaderboard = store.leaderboard.slice(0, 10);
    save(store);
    els.submitForm.hidden = true;
    renderLeaderboard();
  });

  let touchStart = null;
  els.board.addEventListener('touchstart', (e) => {
    const t = e.changedTouches[0]; touchStart = { x: t.clientX, y: t.clientY };
  }, { passive: true });
  els.board.addEventListener('touchend', (e) => {
    if (!touchStart) return;
    const t = e.changedTouches[0];
    const dx = t.clientX - touchStart.x, dy = t.clientY - touchStart.y;
    touchStart = null;
    if (Math.max(Math.abs(dx), Math.abs(dy)) < 24) return;
    move(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'right' : 'left') : (dy > 0 ? 'down' : 'up'));
  }, { passive: true });

  applyThemeIcon();
  initGame();
})();
