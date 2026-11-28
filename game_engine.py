import random
import copy
import json
import os
from collections import deque

SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save_data.json")


def load_save():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {"best_score": 0, "leaderboard": []}


def save_data(data):
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


class Game2048:
    def __init__(self, size=4):
        self.size = size
        self.score = 0
        self.moves = 0
        self.game_over = False
        self.won = False
        self.keep_going = False  # player chose to play past 2048
        self._history = deque(maxlen=20)  # unlimited undo up to 20 moves

        data = load_save()
        self.best_score = data.get("best_score", 0)
        self.leaderboard = data.get("leaderboard", [])

        self.board = [[0] * size for _ in range(size)]
        self._last_spawned = None  # (row, col) of the tile just added
        self._merged_cells = []  # list of (row, col) that just merged
        self._score_delta = 0  # points gained this move
        self.add_tile()
        self.add_tile()

    # ── Persistence ────────────────────────────────────────────────────────────

    def _persist(self):
        data = {"best_score": self.best_score, "leaderboard": self.leaderboard}
        save_data(data)

    def submit_score(self, name="Player"):
        entry = {"name": name, "score": self.score, "moves": self.moves}
        self.leaderboard.append(entry)
        self.leaderboard = sorted(
            self.leaderboard, key=lambda e: e["score"], reverse=True
        )[:10]
        self._persist()

    # ── Tile spawning ──────────────────────────────────────────────────────────

    def add_tile(self):
        empty = [
            (r, c)
            for r in range(self.size)
            for c in range(self.size)
            if self.board[r][c] == 0
        ]
        if empty:
            r, c = random.choice(empty)
            self.board[r][c] = 4 if random.random() < 0.1 else 2
            self._last_spawned = (r, c)

    # ── Undo ───────────────────────────────────────────────────────────────────

    def _save_snapshot(self):
        self._history.append(
            {
                "board": copy.deepcopy(self.board),
                "score": self.score,
                "moves": self.moves,
                "won": self.won,
                "keep_going": self.keep_going,
            }
        )

    def undo(self):
        if not self._history:
            return False
        snap = self._history.pop()
        self.board = snap["board"]
        self.score = snap["score"]
        self.moves = snap["moves"]
        self.won = snap["won"]
        self.keep_going = snap["keep_going"]
        self.game_over = False
        self._last_spawned = None
        self._merged_cells = []
        self._score_delta = 0
        return True

    # ── Core move logic ────────────────────────────────────────────────────────

    def compress(self, row):
        new_row = [v for v in row if v != 0]
        new_row += [0] * (self.size - len(new_row))
        return new_row

    def merge(self, row, merged_indices):
        gained = 0
        for i in range(self.size - 1):
            if row[i] != 0 and row[i] == row[i + 1]:
                row[i] *= 2
                gained += row[i]
                row[i + 1] = 0
                merged_indices.append(i)
                if row[i] == 2048 and not self.keep_going:
                    self.won = True
        return row, gained

    def move_left(self, board, merged_cols):
        """Apply left-move to the given board in place; track merged column indices per row."""
        gained = 0
        for r in range(self.size):
            row = self.compress(board[r])
            mi = []
            row, g = self.merge(row, mi)
            board[r] = self.compress(row)
            gained += g
            for col in mi:
                merged_cols.append((r, col))
        return gained

    def move(self, direction):
        self._save_snapshot()
        original = copy.deepcopy(self.board)
        self._merged_cells = []
        merged_cols = []

        if direction == "left":
            gained = self.move_left(self.board, merged_cols)
            self._merged_cells = merged_cols

        elif direction == "right":
            for r in range(self.size):
                self.board[r] = self.board[r][::-1]
            gained = self.move_left(self.board, merged_cols)
            for r in range(self.size):
                self.board[r] = self.board[r][::-1]
            # un-mirror the merged column indices
            self._merged_cells = [(r, self.size - 1 - c) for r, c in merged_cols]

        elif direction == "up":
            self.board = [list(row) for row in zip(*self.board)]
            gained = self.move_left(self.board, merged_cols)
            self.board = [list(row) for row in zip(*self.board)]
            # after un-transpose: (r, c) in transposed space → (c, r) in original
            self._merged_cells = [(c, r) for r, c in merged_cols]

        elif direction == "down":
            self.board = [list(row) for row in zip(*self.board)]
            for r in range(self.size):
                self.board[r] = self.board[r][::-1]
            gained = self.move_left(self.board, merged_cols)
            for r in range(self.size):
                self.board[r] = self.board[r][::-1]
            self.board = [list(row) for row in zip(*self.board)]
            self._merged_cells = [(self.size - 1 - c, r) for r, c in merged_cols]

        else:
            self._history.pop()  # discard the snapshot we just pushed
            return False

        if self.board == original:
            self._history.pop()  # nothing changed — discard snapshot
            return False

        self._score_delta = gained
        self.score += gained
        self.moves += 1
        if self.score > self.best_score:
            self.best_score = self.score
            self._persist()

        self.add_tile()
        self.check_game_over()
        return True

    # ── Win / game-over ────────────────────────────────────────────────────────

    def check_game_over(self):
        for r in range(self.size):
            for c in range(self.size):
                if self.board[r][c] == 0:
                    return
                if c + 1 < self.size and self.board[r][c] == self.board[r][c + 1]:
                    return
                if r + 1 < self.size and self.board[r][c] == self.board[r + 1][c]:
                    return
        self.game_over = True

    def continue_playing(self):
        """Dismiss win overlay and keep going past 2048."""
        self.keep_going = True
        self.won = False

    def reset(self):
        self.score = 0
        self.moves = 0
        self.board = [[0] * self.size for _ in range(self.size)]
        self._history.clear()
        self.game_over = False
        self.won = False
        self.keep_going = False
        self._last_spawned = None
        self._merged_cells = []
        self._score_delta = 0
        self.add_tile()
        self.add_tile()

    # ── Helpers ────────────────────────────────────────────────────────────────

    def get_max_tile(self):
        return max(max(row) for row in self.board)

    def can_undo(self):
        return len(self._history) > 0
