"""Точка входа ``python -m tetris``.

``--preview`` печатает один кадр и выходит: так можно проверить установку
без дисплея и без curses.
"""

from __future__ import annotations

import argparse
import logging
import sys

from tetris.logging_setup import configure_logging
from tetris.session import GameSession
from tetris.tui import play
from tetris.view import frame_lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tetris",
        description="Тетрис в терминале. Журнал: LOG_LEVEL, LOG_FORMAT, LOG_FILE.",
    )
    parser.add_argument("--seed", type=int, default=None, help="зерно генератора фигур")
    parser.add_argument(
        "--preview",
        action="store_true",
        help="показать один кадр без curses и выйти",
    )
    args = parser.parse_args(argv)
    try:
        configure_logging()
    except (ValueError, OSError):
        return 2
    if args.preview:
        session = GameSession(seed=args.seed)
        sys.stdout.write("\n".join(frame_lines(session.snapshot())) + "\n")
        return 0
    try:
        play(seed=args.seed)
    except SystemExit as exc:
        code = exc.code
        return int(code) if isinstance(code, int) else 1
    except Exception:
        logging.getLogger("tetris").critical("невосстановимый сбой игры", exc_info=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
