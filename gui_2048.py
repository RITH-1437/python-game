import sys
import os
import pygame
import math
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game_engine import Game2048

# ── Window / grid constants ────────────────────────────────────────────────────
WINDOW_W = 560
WINDOW_H = 740
GRID_SIZE = 4
CELL_SIZE = 106
CELL_PAD = 12
GRID_PAD = 20
GRID_W = GRID_SIZE * CELL_SIZE + (GRID_SIZE + 1) * CELL_PAD
GRID_X = (WINDOW_W - GRID_W) // 2
GRID_Y = 210
FPS = 60

# Animation durations (seconds)
SLIDE_DUR = 0.10
POP_DUR = 0.15
BURST_DUR = 0.12
DELTA_DUR = 0.8

# ── Colour palette ─────────────────────────────────────────────────────────────
BG = (18, 18, 26)
GRID_BG = (28, 28, 40)
EMPTY_CELL = (40, 40, 56)
SCORE_BG = (36, 36, 52)
SCORE_LBL = (130, 130, 160)
SCORE_VAL = (240, 240, 255)
BTN_COL = (48, 48, 72)
BTN_HOV = (68, 68, 104)
BTN_TXT = (210, 210, 255)
TITLE_COL = (240, 200, 60)
HINT_COL = (60, 60, 86)
DELTA_COL = (255, 230, 80)

TILE_COLORS = {
    0: ((44, 44, 60), (90, 90, 110)),
    2: ((238, 228, 218), (60, 58, 50)),
    4: ((237, 224, 200), (60, 58, 50)),
    8: ((242, 177, 121), (255, 255, 255)),
    16: ((245, 149, 99), (255, 255, 255)),
    32: ((246, 124, 95), (255, 255, 255)),
    64: ((246, 94, 59), (255, 255, 255)),
    128: ((237, 207, 114), (40, 38, 30)),
    256: ((237, 204, 97), (40, 38, 30)),
    512: ((237, 200, 80), (40, 38, 30)),
    1024: ((237, 197, 63), (40, 38, 30)),
    2048: ((255, 215, 0), (30, 28, 10)),
}


def tile_colors(val):
    return TILE_COLORS.get(val, ((100, 40, 160), (255, 255, 255)))


# ── Helpers ────────────────────────────────────────────────────────────────────
def ease_out(t):
    return 1 - (1 - t) ** 3


def ease_out_back(t):
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def draw_rrect(surf, color, rect, r=12, alpha=None):
    if alpha is not None:
        s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
        pygame.draw.rect(
            s, (*color[:3], alpha), (0, 0, rect[2], rect[3]), border_radius=r
        )
        surf.blit(s, (rect[0], rect[1]))
    else:
        pygame.draw.rect(surf, color, rect, border_radius=r)


def draw_shadow(surf, rect, r=12, off=5, a=50):
    s = pygame.Surface((rect[2] + off, rect[3] + off), pygame.SRCALPHA)
    pygame.draw.rect(s, (0, 0, 0, a), (off, off, rect[2], rect[3]), border_radius=r)
    surf.blit(s, (rect[0], rect[1]))


def blit_centered(surf, rendered, cx, cy):
    surf.blit(rendered, rendered.get_rect(center=(cx, cy)))


def lerp(a, b, t):
    return a + (b - a) * t


# ── Sound generation ───────────────────────────────────────────────────────────
def make_beep(freq=440, duration=0.05, volume=0.15, sample_rate=44100):
    import array, math as _math

    n = int(sample_rate * duration)
    buf = array.array("h", [0] * n)
    for i in range(n):
        t = i / sample_rate
        env = 1.0 - (i / n)  # simple linear fade-out
        buf[i] = int(32767 * volume * env * _math.sin(2 * _math.pi * freq * t))
    sound = pygame.sndarray.make_sound(buf)
    return sound


# ── Animation objects ──────────────────────────────────────────────────────────
class SlidingTile:
    """A tile that slides from (src_row, src_col) to (dst_row, dst_col)."""

    def __init__(self, value, src_row, src_col, dst_row, dst_col, born):
        self.value = value
        self.src_row = src_row
        self.src_col = src_col
        self.dst_row = dst_row
        self.dst_col = dst_col
        self.born = born
        self.done = False

    def progress(self, now):
        return min((now - self.born) / SLIDE_DUR, 1.0)

    def pixel_pos(self, now, cell_rect_fn):
        t = ease_out(self.progress(now))
        sr = cell_rect_fn(self.src_row, self.src_col)
        dr = cell_rect_fn(self.dst_row, self.dst_col)
        x = lerp(sr.x, dr.x, t)
        y = lerp(sr.y, dr.y, t)
        return x, y


class BurstTile:
    """A tile that scales up briefly (merge burst) then settles."""

    def __init__(self, value, row, col, born):
        self.value = value
        self.row = row
        self.col = col
        self.born = born

    def scale(self, now):
        t = min((now - self.born) / BURST_DUR, 1.0)
        return 1.0 + 0.25 * math.sin(t * math.pi)  # 0→peak→0 overshoot

    def done(self, now):
        return (now - self.born) >= BURST_DUR


class SpawnTile:
    """A tile that pops in (scale 0 → 1) when first spawned."""

    def __init__(self, value, row, col, born):
        self.value = value
        self.row = row
        self.col = col
        self.born = born

    def scale(self, now):
        t = min((now - self.born) / POP_DUR, 1.0)
        return ease_out_back(t)

    def done(self, now):
        return (now - self.born) >= POP_DUR


class ScoreDelta:
    """Floating '+N' label that rises and fades."""

    def __init__(self, value, x, y, born):
        self.value = value
        self.x = x
        self.y = y
        self.born = born

    def alpha(self, now):
        t = min((now - self.born) / DELTA_DUR, 1.0)
        return int(255 * (1 - t))

    def pos(self, now):
        t = min((now - self.born) / DELTA_DUR, 1.0)
        return self.x, self.y - 40 * ease_out(t)

    def done(self, now):
        return (now - self.born) >= DELTA_DUR


# ── Screen enum ────────────────────────────────────────────────────────────────
SCREEN_GAME = "game"
SCREEN_LEADERBOARD = "leaderboard"
SCREEN_NAME_ENTRY = "name_entry"


# ── Main GUI class ─────────────────────────────────────────────────────────────
class GUI2048:
    def __init__(self):
        pygame.init()
        pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        pygame.display.set_caption("2048")
        self.clock = pygame.time.Clock()

        # Fonts
        self.f_title = pygame.font.SysFont("segoeui", 54, bold=True)
        self.f_slbl = pygame.font.SysFont("segoeui", 13, bold=True)
        self.f_sval = pygame.font.SysFont("segoeui", 22, bold=True)
        self.f_btn = pygame.font.SysFont("segoeui", 15, bold=True)
        self.f_big = pygame.font.SysFont("segoeui", 36, bold=True)
        self.f_mid = pygame.font.SysFont("segoeui", 28, bold=True)
        self.f_small = pygame.font.SysFont("segoeui", 21, bold=True)
        self.f_xsmall = pygame.font.SysFont("segoeui", 17, bold=True)
        self.f_over = pygame.font.SysFont("segoeui", 44, bold=True)
        self.f_sub = pygame.font.SysFont("segoeui", 17)
        self.f_hint = pygame.font.SysFont("segoeui", 12)
        self.f_delta = pygame.font.SysFont("segoeui", 20, bold=True)
        self.f_lb = pygame.font.SysFont("segoeui", 18, bold=True)
        self.f_lb_hd = pygame.font.SysFont("segoeui", 26, bold=True)
        self.f_input = pygame.font.SysFont("segoeui", 22)

        # Sounds
        try:
            self.snd_move = make_beep(300, 0.04, 0.12)
            self.snd_merge = make_beep(520, 0.07, 0.18)
            self.snd_win = make_beep(880, 0.20, 0.22)
            self.snd_over = make_beep(160, 0.25, 0.20)
            self.sounds_ok = True
        except Exception:
            self.sounds_ok = False

        self.game = Game2048()
        self.current_screen = SCREEN_GAME

        # Animation state
        self.sliding: list[SlidingTile] = []
        self.bursting: list[BurstTile] = []
        self.spawning: list[SpawnTile] = []
        self.deltas: list[ScoreDelta] = []

        # Board snapshot used for rendering while sliding is in progress
        self._board_snapshot = [row[:] for row in self.game.board]

        # Timer
        self._start_time = time.time()
        self._elapsed = 0.0
        self._paused = False

        # Name entry for leaderboard
        self._name_input = ""
        self._name_cursor_vis = True
        self._name_cursor_timer = 0.0

        # Buttons defined per-screen
        self._buttons_game = self._make_game_buttons()
        self._buttons_lb = self._make_lb_buttons()

        self._just_won = False

    # ── Button helpers ─────────────────────────────────────────────────────────

    def _make_game_buttons(self):
        y = GRID_Y - 48
        return [
            ("New", pygame.Rect(GRID_X, y, 80, 32), "restart"),
            ("Undo", pygame.Rect(GRID_X + 88, y, 72, 32), "undo"),
            ("Scores", pygame.Rect(GRID_X + 168, y, 84, 32), "leaderboard"),
        ]

    def _make_lb_buttons(self):
        return [
            ("Back", pygame.Rect(GRID_X, WINDOW_H - 70, 90, 36), "back"),
            ("Clear", pygame.Rect(GRID_X + 100, WINDOW_H - 70, 90, 36), "clear"),
        ]

    # ── Cell rect ─────────────────────────────────────────────────────────────

    def cell_rect(self, row, col):
        x = GRID_X + CELL_PAD + col * (CELL_SIZE + CELL_PAD)
        y = GRID_Y + CELL_PAD + row * (CELL_SIZE + CELL_PAD)
        return pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)

    # ── Tile font ─────────────────────────────────────────────────────────────

    def tile_font(self, val):
        if val < 100:
            return self.f_big
        if val < 1000:
            return self.f_mid
        if val < 10000:
            return self.f_small
        return self.f_xsmall

    # ── Move / input ──────────────────────────────────────────────────────────

    def do_move(self, direction):
        if self.game.game_over:
            return
        if self.game.won and not self.game.keep_going:
            return

        # snapshot before move for slide animation origin
        before = [row[:] for row in self.game.board]
        moved = self.game.move(direction)
        if not moved:
            return

        now = time.time()
        self._compute_slide_animations(before, self.game.board, now)

        # Spawn animation for new tile
        if self.game._last_spawned:
            r, c = self.game._last_spawned
            self.spawning.append(
                SpawnTile(self.game.board[r][c], r, c, now + SLIDE_DUR)
            )

        # Merge burst animations
        for r, c in self.game._merged_cells:
            self.bursting.append(
                BurstTile(self.game.board[r][c], r, c, now + SLIDE_DUR)
            )

        # Score delta
        if self.game._score_delta > 0:
            cx = GRID_X + GRID_W // 2
            cy = GRID_Y - 10
            self.deltas.append(ScoreDelta(f"+{self.game._score_delta}", cx, cy, now))

        # Update snapshot used during slide
        self._board_snapshot = before

        # Sound
        if self.sounds_ok:
            if self.game._merged_cells:
                self.snd_merge.play()
            else:
                self.snd_move.play()

        # Win / game over sounds (fire once)
        if self.game.won and not self._just_won:
            self._just_won = True
            if self.sounds_ok:
                self.snd_win.play()
        if self.game.game_over:
            if self.sounds_ok:
                self.snd_over.play()

    def _compute_slide_animations(self, before, after, now):
        """For each cell in `after`, find where it came from in `before` and create a SlidingTile."""
        self.sliding.clear()
        used = [[False] * self.game.size for _ in range(self.game.size)]
        for dr in range(self.game.size):
            for dc in range(self.game.size):
                val = after[dr][dc]
                if val == 0:
                    continue
                # find the closest source cell with same value (simple heuristic)
                best = None
                best_dist = 999
                for sr in range(self.game.size):
                    for sc in range(self.game.size):
                        if not used[sr][sc] and before[sr][sc] == val:
                            d = abs(sr - dr) + abs(sc - dc)
                            if d < best_dist:
                                best_dist = d
                                best = (sr, sc)
                if best and best != (dr, dc):
                    used[best[0]][best[1]] = True
                    self.sliding.append(SlidingTile(val, best[0], best[1], dr, dc, now))

    def do_undo(self):
        if self.game.undo():
            self._just_won = False
            self.sliding.clear()
            self.bursting.clear()
            self.spawning.clear()
            self._board_snapshot = [row[:] for row in self.game.board]

    def do_restart(self):
        self.game.reset()
        self._just_won = False
        self.sliding.clear()
        self.bursting.clear()
        self.spawning.clear()
        self.deltas.clear()
        self._board_snapshot = [row[:] for row in self.game.board]
        self._start_time = time.time()
        self._elapsed = 0.0

    # ── Drawing ───────────────────────────────────────────────────────────────

    def _draw_header(self):
        t = self.f_title.render("2048", True, TITLE_COL)
        self.screen.blit(t, (GRID_X, 22))

        # Score boxes
        for i, (label, val) in enumerate(
            [("SCORE", self.game.score), ("BEST", self.game.best_score)]
        ):
            x = GRID_X + GRID_W - 175 + i * 92
            r = pygame.Rect(x, 20, 84, 56)
            draw_rrect(self.screen, SCORE_BG, r, 10)
            lbl = self.f_slbl.render(label, True, SCORE_LBL)
            self.screen.blit(lbl, lbl.get_rect(centerx=x + 42, top=26))
            v = self.f_sval.render(str(val), True, SCORE_VAL)
            self.screen.blit(v, v.get_rect(centerx=x + 42, top=42))

        # Timer + moves
        elapsed = self._elapsed if self._paused else time.time() - self._start_time
        mins, secs = divmod(int(elapsed), 60)
        timer_str = f"{mins:02d}:{secs:02d}"
        info = self.f_hint.render(
            f"Moves: {self.game.moves}   Time: {timer_str}", True, HINT_COL
        )
        self.screen.blit(info, (GRID_X, 86))

        # Hint subtitle
        hint = self.f_hint.render("Join tiles to reach 2048!", True, HINT_COL)
        self.screen.blit(hint, (GRID_X, 100))

    def _draw_buttons(self, buttons):
        mx, my = pygame.mouse.get_pos()
        for label, rect, _ in buttons:
            hover = rect.collidepoint(mx, my)
            draw_rrect(self.screen, BTN_HOV if hover else BTN_COL, rect, 8)
            txt = self.f_btn.render(label, True, BTN_TXT)
            self.screen.blit(txt, txt.get_rect(center=rect.center))

    def _draw_grid_bg(self):
        gr = pygame.Rect(GRID_X, GRID_Y, GRID_W, GRID_W)
        draw_rrect(self.screen, GRID_BG, gr, 14)
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                draw_rrect(self.screen, EMPTY_CELL, self.cell_rect(r, c), 8)

    def _draw_single_tile(self, val, x, y, scale=1.0):
        if val == 0:
            return
        bg, fg = tile_colors(val)
        w = int(CELL_SIZE * scale)
        h = int(CELL_SIZE * scale)
        ox = int(x + (CELL_SIZE - w) / 2)
        oy = int(y + (CELL_SIZE - h) / 2)
        draw_shadow(self.screen, (ox, oy, w, h), r=8)
        draw_rrect(self.screen, bg, (ox, oy, w, h), r=8)
        font = self.tile_font(val)
        label = font.render(str(val), True, fg)
        blit_centered(self.screen, label, ox + w // 2, oy + h // 2)

    def _draw_tiles(self, now):
        # Determine which cells are covered by a sliding tile (don't double-draw)
        sliding_dsts = {
            (s.dst_row, s.dst_col) for s in self.sliding if s.progress(now) < 1.0
        }
        bursting_cells = {(b.row, b.col) for b in self.bursting if not b.done(now)}
        spawning_cells = {(sp.row, sp.col) for sp in self.spawning if not sp.done(now)}

        # Draw static tiles (those not being animated)
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                val = self.game.board[r][c]
                if val == 0:
                    continue
                if (r, c) in sliding_dsts:
                    continue
                if (r, c) in bursting_cells:
                    continue
                if (r, c) in spawning_cells:
                    continue
                cr = self.cell_rect(r, c)
                self._draw_single_tile(val, cr.x, cr.y)

        # Sliding tiles
        remaining_slides = []
        for s in self.sliding:
            p = s.progress(now)
            px, py = s.pixel_pos(now, self.cell_rect)
            self._draw_single_tile(s.value, px, py)
            if p < 1.0:
                remaining_slides.append(s)
        self.sliding = remaining_slides

        # Merge burst tiles
        remaining_bursts = []
        for b in self.bursting:
            if not b.done(now):
                cr = self.cell_rect(b.row, b.col)
                self._draw_single_tile(b.value, cr.x, cr.y, scale=b.scale(now))
                remaining_bursts.append(b)
            else:
                pass  # tile will now render as a static tile
        self.bursting = remaining_bursts

        # Spawn (pop) tiles
        remaining_spawns = []
        for sp in self.spawning:
            if not sp.done(now):
                cr = self.cell_rect(sp.row, sp.col)
                self._draw_single_tile(
                    sp.value, cr.x, cr.y, scale=max(sp.scale(now), 0.01)
                )
                remaining_spawns.append(sp)
        self.spawning = remaining_spawns

        # Score delta floaters
        remaining_deltas = []
        for d in self.deltas:
            if not d.done(now):
                px, py = d.pos(now)
                a = d.alpha(now)
                s = pygame.Surface((120, 30), pygame.SRCALPHA)
                lbl = self.f_delta.render(d.value, True, (*DELTA_COL, a))
                s.blit(lbl, lbl.get_rect(center=(60, 15)))
                self.screen.blit(s, (px - 60, py - 15))
                remaining_deltas.append(d)
        self.deltas = remaining_deltas

    def _draw_overlay(self):
        if self.game.won and not self.game.keep_going:
            self._draw_modal(
                "(240,200,60)",
                "You Win!",
                "Keep going or press R to restart",
                extra_btn=("Keep Going", "keep_going"),
                color=(240, 200, 60),
            )
        elif self.game.game_over:
            self._draw_modal(
                "(200,60,60)",
                "Game Over!",
                "Press R to restart or U to undo",
                color=(200, 60, 60),
            )

    def _draw_modal(self, _, msg, sub, extra_btn=None, color=(200, 60, 60)):
        gr = pygame.Rect(GRID_X, GRID_Y, GRID_W, GRID_W)
        draw_rrect(self.screen, color, gr, 14, alpha=210)
        cy = GRID_Y + GRID_W // 2
        t = self.f_over.render(msg, True, (255, 255, 255))
        blit_centered(self.screen, t, WINDOW_W // 2, cy - 28)
        s = self.f_sub.render(sub, True, (230, 230, 230))
        blit_centered(self.screen, s, WINDOW_W // 2, cy + 16)
        if extra_btn:
            label, action = extra_btn
            bx = WINDOW_W // 2 - 65
            by = cy + 48
            br = pygame.Rect(bx, by, 130, 36)
            mx, my = pygame.mouse.get_pos()
            draw_rrect(
                self.screen, BTN_HOV if br.collidepoint(mx, my) else BTN_COL, br, 8
            )
            bt = self.f_btn.render(label, True, BTN_TXT)
            blit_centered(self.screen, bt, br.centerx, br.centery)
            self._keep_going_btn = br
        else:
            self._keep_going_btn = None

    # ── Leaderboard screen ────────────────────────────────────────────────────

    def _draw_leaderboard(self):
        self.screen.fill(BG)
        title = self.f_lb_hd.render("Leaderboard", True, TITLE_COL)
        self.screen.blit(title, title.get_rect(centerx=WINDOW_W // 2, top=40))

        board = self.game.leaderboard
        if not board:
            msg = self.f_sub.render(
                "No scores yet. Play a game first!", True, SCORE_LBL
            )
            blit_centered(self.screen, msg, WINDOW_W // 2, 200)
        else:
            headers = ["#", "Name", "Score", "Moves"]
            widths = [40, 200, 120, 100]
            xs = [GRID_X, GRID_X + 40, GRID_X + 240, GRID_X + 360]
            hy = 100
            for h, x in zip(headers, xs):
                ht = self.f_slbl.render(h, True, SCORE_LBL)
                self.screen.blit(ht, (x, hy))
            pygame.draw.line(
                self.screen, SCORE_BG, (GRID_X, hy + 18), (GRID_X + GRID_W, hy + 18), 1
            )

            for i, entry in enumerate(board[:10]):
                y = hy + 34 + i * 38
                row_bg = (28, 28, 42) if i % 2 == 0 else (32, 32, 48)
                draw_rrect(self.screen, row_bg, (GRID_X - 4, y - 6, GRID_W + 8, 32), 6)
                medal = ["🥇", "🥈", "🥉"]
                rank = medal[i] if i < 3 else f"{i + 1}."
                data = [
                    rank,
                    entry.get("name", "?"),
                    str(entry.get("score", 0)),
                    str(entry.get("moves", 0)),
                ]
                col = (255, 215, 0) if i == 0 else (220, 220, 255)
                for text, x in zip(data, xs):
                    t = self.f_lb.render(text, True, col)
                    self.screen.blit(t, (x, y))

        self._draw_buttons(self._buttons_lb)
        pygame.display.flip()

    # ── Name entry screen ─────────────────────────────────────────────────────

    def _draw_name_entry(self, now):
        self.screen.fill(BG)
        title = self.f_lb_hd.render("Enter Your Name", True, TITLE_COL)
        self.screen.blit(title, title.get_rect(centerx=WINDOW_W // 2, top=160))

        score_txt = self.f_sub.render(
            f"Score: {self.game.score}   Moves: {self.game.moves}", True, SCORE_LBL
        )
        blit_centered(self.screen, score_txt, WINDOW_W // 2, 220)

        box = pygame.Rect(GRID_X, 270, GRID_W, 44)
        draw_rrect(self.screen, SCORE_BG, box, 8)

        # Blinking cursor
        self._name_cursor_timer += self.clock.get_time() / 1000.0
        if self._name_cursor_timer > 0.5:
            self._name_cursor_vis = not self._name_cursor_vis
            self._name_cursor_timer = 0.0

        display = self._name_input + ("|" if self._name_cursor_vis else " ")
        inp = self.f_input.render(display, True, SCORE_VAL)
        self.screen.blit(inp, inp.get_rect(midleft=(box.x + 10, box.centery)))

        confirm = pygame.Rect(WINDOW_W // 2 - 60, 340, 120, 38)
        mx, my = pygame.mouse.get_pos()
        draw_rrect(
            self.screen,
            BTN_HOV if confirm.collidepoint(mx, my) else BTN_COL,
            confirm,
            8,
        )
        ct = self.f_btn.render("Save Score", True, BTN_TXT)
        blit_centered(self.screen, ct, confirm.centerx, confirm.centery)
        self._name_confirm_btn = confirm

        hint = self.f_hint.render("Press Enter to save, Esc to skip", True, HINT_COL)
        blit_centered(self.screen, hint, WINDOW_W // 2, 400)
        pygame.display.flip()

    # ── Bottom hint bar ───────────────────────────────────────────────────────

    def _draw_bottom_hint(self):
        hint = self.f_hint.render(
            "Arrow/WASD: move   U: undo   R: restart   ESC: quit", True, HINT_COL
        )
        self.screen.blit(
            hint, hint.get_rect(centerx=WINDOW_W // 2, bottom=WINDOW_H - 10)
        )

    # ── Event handling ────────────────────────────────────────────────────────

    def _handle_game_event(self, event):
        if event.type == pygame.KEYDOWN:
            k = event.key
            if k in (pygame.K_LEFT, pygame.K_a):
                self.do_move("left")
            elif k in (pygame.K_RIGHT, pygame.K_d):
                self.do_move("right")
            elif k in (pygame.K_UP, pygame.K_w):
                self.do_move("up")
            elif k in (pygame.K_DOWN, pygame.K_s):
                self.do_move("down")
            elif k == pygame.K_u:
                self.do_undo()
            elif k == pygame.K_r:
                self.do_restart()
            elif k == pygame.K_ESCAPE:
                return False

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            for label, rect, action in self._buttons_game:
                if rect.collidepoint(mx, my):
                    if action == "restart":
                        self.do_restart()
                    elif action == "undo":
                        self.do_undo()
                    elif action == "leaderboard":
                        self.current_screen = SCREEN_LEADERBOARD
            # Keep Going button on win overlay
            if hasattr(self, "_keep_going_btn") and self._keep_going_btn:
                if self._keep_going_btn.collidepoint(mx, my):
                    self.game.continue_playing()

        return True

    def _handle_lb_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.current_screen = SCREEN_GAME
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            for label, rect, action in self._buttons_lb:
                if rect.collidepoint(mx, my):
                    if action == "back":
                        self.current_screen = SCREEN_GAME
                    elif action == "clear":
                        self.game.leaderboard = []
                        self.game._persist()

    def _handle_name_event(self, event):
        if event.type == pygame.KEYDOWN:
            k = event.key
            if k == pygame.K_RETURN:
                self._submit_name()
            elif k == pygame.K_ESCAPE:
                self.current_screen = SCREEN_GAME
                self.do_restart()
            elif k == pygame.K_BACKSPACE:
                self._name_input = self._name_input[:-1]
            elif event.unicode and len(self._name_input) < 16:
                self._name_input += event.unicode
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if hasattr(
                self, "_name_confirm_btn"
            ) and self._name_confirm_btn.collidepoint(*event.pos):
                self._submit_name()

    def _submit_name(self):
        name = self._name_input.strip() or "Player"
        self.game.submit_score(name)
        self._name_input = ""
        self.current_screen = SCREEN_LEADERBOARD
        self.do_restart()

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run(self):
        running = True
        prev_game_over = False

        while running:
            now = time.time()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                if self.current_screen == SCREEN_GAME:
                    if not self._handle_game_event(event):
                        running = False
                elif self.current_screen == SCREEN_LEADERBOARD:
                    self._handle_lb_event(event)
                elif self.current_screen == SCREEN_NAME_ENTRY:
                    self._handle_name_event(event)

            # Trigger name entry when game just ended
            if (
                self.current_screen == SCREEN_GAME
                and self.game.game_over
                and not prev_game_over
            ):
                prev_game_over = True
            if prev_game_over and self.game.game_over:
                # Will transition to name entry on next R press — handled in do_restart pathway
                pass
            if not self.game.game_over:
                prev_game_over = False

            # Draw
            if self.current_screen == SCREEN_GAME:
                self.screen.fill(BG)
                self._draw_header()
                self._draw_buttons(self._buttons_game)
                self._draw_grid_bg()
                self._draw_tiles(now)
                self._draw_overlay()
                self._draw_bottom_hint()
                pygame.display.flip()

            elif self.current_screen == SCREEN_LEADERBOARD:
                self._draw_leaderboard()

            elif self.current_screen == SCREEN_NAME_ENTRY:
                self._draw_name_entry(now)

            self.clock.tick(FPS)

        pygame.quit()


def run_gui():
    GUI2048().run()


if __name__ == "__main__":
    run_gui()
