"""Текстовый кадр партии. Его проверяют тесты, curses только выводит строки на экран."""

from __future__ import annotations

import logging
from typing import cast

from tetris.session import MatchView

logger = logging.getLogger("tetris.view")

GLYPHS: dict[str, str] = {
    "I": "II",
    "O": "OO",
    "T": "TT",
    "J": "JJ",
    "L": "LL",
    "S": "SS",
    "Z": "ZZ",
}


def frame_lines(view: MatchView, *, paused: bool = False) -> list[str]:
    """Собрать кадр. Битая сетка логируется как ERROR и пробрасывается наверх."""

    try:
        return _frame(view, paused=paused)
    except Exception:
        logger.error("кадр собрать не удалось", exc_info=True)
        raise


def _frame(view: MatchView, *, paused: bool) -> list[str]:
    width = view["width"]
    height = view["height"]
    cells = view["cells"]
    if len(cells) != height or any(len(row) != width for row in cells):
        raise ValueError("сетка не совпадает с размером поля")
    lines = [
        f"счёт {view['score']}   линии {view['lines']}   уровень {view['level']}",
        "┌" + "──" * width + "┐",
    ]
    for row in cells:
        body = "".join(_glyph(cell) for cell in row)
        lines.append("│" + body + "│")
    lines.append("└" + "──" * width + "┘")
    lines.append(f"дальше: {view['next'] or '—'}")
    if paused:
        lines.append("пауза")
    if view["over"]:
        lines.append("партия окончена")
    return lines


def _glyph(cell: object) -> str:
    if cell is None:
        return "· "
    return GLYPHS[cast(str, cell)]
