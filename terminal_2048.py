import sys
import os
import time
import msvcrt

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich.live import Live
from rich.columns import Columns
from rich.console import Group
from rich import box

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game_engine import Game2048

console = Console()

TILE_STYLES = {
    0: ("grey23", "grey35"),
    2: ("cornsilk1", "grey15"),
    4: ("wheat1", "grey15"),
    8: ("dark_orange", "white"),
    16: ("orange_red1", "white"),
    32: ("red1", "white"),
    64: ("red3", "white"),
    128: ("yellow1", "grey15"),
    256: ("yellow2", "grey15"),
    512: ("gold1", "grey15"),
    1024: ("orange1", "grey15"),
    2048: ("bright_yellow", "grey15"),
}


def tile_style(val):
    bg, fg = TILE_STYLES.get(val, ("magenta", "white"))
    return f"bold {fg} on {bg}"


def render_board(game):
    table = Table(
        show_header=False,
        box=box.ROUNDED,
        padding=(1, 3),
        border_style="bright_black",
        show_edge=True,
        expand=False,
    )
    for _ in range(game.size):
        table.add_column(justify="center", min_width=6)

    for r, row in enumerate(game.board):
        cells = []
        for c, val in enumerate(row):
            label = str(val) if val != 0 else "·"
            style = tile_style(val)
            t = Text(label, style=style, justify="center")
            # Highlight newly spawned tile
            if game._last_spawned == (r, c):
                t = Text(label, style=f"bold white on dark_green", justify="center")
            # Highlight merged tiles
            if (r, c) in (game._merged_cells or []):
                t = Text(label, style=f"bold white on bright_magenta", justify="center")
            cells.append(t)
        table.add_row(*cells)
    return table


def render_scores(game):
    s = Text()
    s.append("SCORE\n", style="bold bright_black")
    s.append(f"{game.score}", style="bold bright_white")
    b = Text()
    b.append("BEST\n", style="bold bright_black")
    b.append(f"{game.best_score}", style="bold bright_yellow")

    delta = Text()
    if game._score_delta and game._score_delta > 0:
        delta.append(f"  +{game._score_delta}", style="bold bright_yellow")

    sp = Panel(s, border_style="bright_black", padding=(0, 2))
    bp = Panel(b, border_style="bright_black", padding=(0, 2))
    dp = Panel(delta, border_style="bright_black", padding=(0, 1))
    return Columns([sp, bp, dp])


def render_stats(game, elapsed):
    mins, secs = divmod(int(elapsed), 60)
    t = Text()
    t.append(f"  Moves: ", style="bright_black")
    t.append(str(game.moves), style="bold white")
    t.append(f"   Time: ", style="bright_black")
    t.append(f"{mins:02d}:{secs:02d}", style="bold cyan")
    t.append(f"   Max tile: ", style="bright_black")
    t.append(str(game.get_max_tile()), style="bold bright_yellow")
    return t


def render_help():
    t = Text()
    t.append("  Arrows/WASD", style="bold cyan")
    t.append(" Move   ")
    t.append("U", style="bold yellow")
    t.append(" Undo   ")
    t.append("R", style="bold green")
    t.append(" Restart   ")
    t.append("Q", style="bold red")
    t.append(" Quit")
    return Panel(t, border_style="bright_black", padding=(0, 0))


def render_status(game):
    if game.won and not game.keep_going:
        return Panel(
            Align.center(
                Text(
                    "YOU WIN!  Press K to keep going or R to restart.",
                    style="bold bright_yellow",
                )
            ),
            border_style="yellow",
        )
    if game.game_over:
        return Panel(
            Align.center(
                Text("GAME OVER!  Press R to restart or U to undo.", style="bold red")
            ),
            border_style="red",
        )
    return None


def render_leaderboard(game):
    lb = game.leaderboard
    if not lb:
        return Panel(
            Align.center(Text("No scores yet.", style="bright_black")),
            title="[bold yellow]Leaderboard[/]",
            border_style="bright_black",
        )
    t = Text()
    t.append(
        f"{'#':<4}{'Name':<18}{'Score':>8}{'Moves':>8}\n", style="bold bright_black"
    )
    medals = ["🥇", "🥈", "🥉"]
    for i, e in enumerate(lb[:5]):
        rank = medals[i] if i < 3 else f"{i + 1}."
        name = e.get("name", "?")[:14]
        score = e.get("score", 0)
        moves = e.get("moves", 0)
        color = "bright_yellow" if i == 0 else "white"
        t.append(f"{rank:<4}{name:<18}{score:>8}{moves:>8}\n", style=color)
    return Panel(t, title="[bold yellow]Top Scores[/]", border_style="bright_black")


def render_screen(game, elapsed):
    title = Panel(
        Align.center(Text("  2 0 4 8  ", style="bold bright_yellow on grey15")),
        border_style="yellow",
        padding=(0, 0),
    )
    scores = render_scores(game)
    stats = render_stats(game, elapsed)
    board = Panel(
        Align.center(render_board(game)), border_style="bright_black", padding=(0, 1)
    )
    lb_panel = render_leaderboard(game)
    help_bar = render_help()
    status = render_status(game)

    parts = [title, scores, stats, board]
    if status:
        parts.append(status)
    parts += [lb_panel, help_bar]

    return Panel(
        Group(*parts),
        border_style="bright_black",
        padding=(0, 1),
        title="[bold yellow]2048[/]",
    )


def get_key():
    key = msvcrt.getch()
    if key == b"\xe0":
        key2 = msvcrt.getch()
        return {b"H": "up", b"P": "down", b"K": "left", b"M": "right"}.get(key2)
    return {
        b"w": "up",
        b"W": "up",
        b"s": "down",
        b"S": "down",
        b"a": "left",
        b"A": "left",
        b"d": "right",
        b"D": "right",
        b"u": "undo",
        b"U": "undo",
        b"r": "restart",
        b"R": "restart",
        b"k": "keep",
        b"K": "keep",
        b"q": "quit",
        b"Q": "quit",
        b"\x03": "quit",
    }.get(key)


def run_terminal():
    game = Game2048()
    start = time.time()

    with Live(
        render_screen(game, 0), console=console, refresh_per_second=4, screen=True
    ) as live:
        while True:
            elapsed = time.time() - start
            action = get_key()

            if action is None:
                live.update(render_screen(game, elapsed))
                continue

            if action == "quit":
                break
            elif action == "restart":
                game.reset()
                start = time.time()
            elif action == "undo":
                game.undo()
            elif action == "keep":
                if game.won:
                    game.continue_playing()
            elif action in ("up", "down", "left", "right"):
                if not game.game_over:
                    if not (game.won and not game.keep_going):
                        game.move(action)

            live.update(render_screen(game, time.time() - start))

    console.clear()
    console.print(
        f"\n[bold yellow]Thanks for playing 2048![/]  Final score: [bold white]{game.score}[/]\n"
    )


if __name__ == "__main__":
    run_terminal()
