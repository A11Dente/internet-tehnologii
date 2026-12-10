"""Колодец: занятые клетки, проверка места и снятие заполненных рядов.

Здесь нет очков и генератора фигур — только геометрия поля.
"""

from __future__ import annotations

from collections.abc import Iterable


class Board:
    """Прямоугольная сетка. ``None`` — пустая клетка, иначе буква фигуры."""

    def __init__(self, width: int, height: int) -> None:
        if width <= 0 or height <= 0:
            raise ValueError("размеры поля должны быть положительными")
        self.width = width
        self.height = height
        self.cells: list[list[str | None]] = [[None for _ in range(width)] for _ in range(height)]

    def fits(self, blocks: Iterable[tuple[int, int]]) -> bool:
        """Можно ли занять эти клетки. Над потолком (y < 0) место ещё свободно."""

        for x, y in blocks:
            if x < 0 or x >= self.width or y >= self.height:
                return False
            if y < 0:
                continue
            if self.cells[y][x] is not None:
                return False
        return True

    def lock(self, blocks: Iterable[tuple[int, int]], kind: str) -> int:
        """Записать фигуру в сетку и вернуть, сколько рядов при этом сгорело."""

        for x, y in blocks:
            if y < 0 or y >= self.height or x < 0 or x >= self.width:
                continue
            self.cells[y][x] = kind
        return self.clear_full_rows()

    def clear_full_rows(self) -> int:
        """Удалить сплошные ряды. Новая пустота появляется сверху."""

        kept = [row for row in self.cells if any(cell is None for cell in row)]
        removed = self.height - len(kept)
        if removed:
            blank: list[list[str | None]] = [
                [None for _ in range(self.width)] for _ in range(removed)
            ]
            self.cells = blank + kept
        return removed
