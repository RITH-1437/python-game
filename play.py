import sys
import os
import argparse

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.align import Align

    RICH = True
except ImportError:
    RICH = False


def check_deps():
    missing = []
    try:
        import pygame
    except ImportError:
        missing.append("pygame-ce")
    try:
        import rich
    except ImportError:
        missing.append("rich")
    return missing


def print_menu():
    if RICH:
        console = Console()
        t = Text(justify="center")
        t.append("\n  2 0 4 8\n", style="bold bright_yellow")
        t.append("  A Python Game\n", style="bright_black")
        console.print(Panel(Align.center(t), border_style="yellow"))
        console.print()
        console.print("  [bold cyan][1][/]  Play in [bold]GUI Window[/]  (pygame)")
        console.print("  [bold cyan][2][/]  Play in [bold]Terminal[/]    (rich)")
        console.print("  [bold cyan][Q][/]  Quit")
        console.print()
    else:
        print("\n" + "=" * 38)
        print("         2 0 4 8  —  A Python Game")
        print("=" * 38)
        print("\n  [1]  Play in GUI Window  (pygame)")
        print("  [2]  Play in Terminal    (rich)")
        print("  [Q]  Quit\n")


def main():
    parser = argparse.ArgumentParser(description="2048 Game Launcher")
    parser.add_argument("--gui", action="store_true", help="Launch GUI directly")
    parser.add_argument(
        "--terminal", action="store_true", help="Launch Terminal directly"
    )
    args = parser.parse_args()

    missing = check_deps()
    if missing:
        print(f"[!] Missing packages: {', '.join(missing)}")
        print(f"    Run: pip install {' '.join(missing)}")
        sys.exit(1)

    if args.gui:
        from gui_2048 import run_gui

        run_gui()
        return

    if args.terminal:
        from terminal_2048 import run_terminal

        run_terminal()
        return

    # Interactive menu — loop so user can play again without re-launching
    while True:
        print_menu()
        choice = input("  Choose [1/2/Q]: ").strip().lower()

        if choice == "1":
            from gui_2048 import run_gui

            run_gui()
            print("\n  [GUI session ended]")
        elif choice == "2":
            from terminal_2048 import run_terminal

            run_terminal()
            print("\n  [Terminal session ended]")
        elif choice in ("q", "quit", "exit"):
            print("\n  Goodbye!\n")
            break
        else:
            print("  Invalid choice. Please enter 1, 2 or Q.\n")


if __name__ == "__main__":
    main()
