"""Каталог тетромино, повороты и стенные выталкивания.

Фигуры заданы одной базовой позой. Остальные позы получаются поворотом
по часовой стрелке на экране, где ось Y смотрит вниз. Так набор нельзя
случайно «перепутать» ручной таблицей, и его же проверяют тесты.
"""

from __future__ import annotations

from dataclasses import dataclass

# Порядок важен для «мешка»: из этих семи букв собирается случайная очередь.
KINDS: tuple[str, ...] = ("I", "O", "T", "J", "L", "S", "Z")

# Клетка (x, y) относительно якоря. Ноль — левый верхний угол базовой позы.
_BASES: dict[str, tuple[tuple[int, int], ...]] = {
    "I": ((0, 0), (1, 0), (2, 0), (3, 0)),
    "O": ((0, 0), (1, 0), (0, 1), (1, 1)),
    "T": ((0, 0), (1, 0), (2, 0), (1, 1)),
    "J": ((0, 0), (0, 1), (1, 1), (2, 1)),
    "L": ((2, 0), (0, 1), (1, 1), (2, 1)),
    "S": ((1, 0), (2, 0), (0, 1), (1, 1)),
    "Z": ((0, 0), (1, 0), (1, 1), (2, 1)),
}

# Сначала пробуем повернуть на месте, затем выталкиваем фигуру из стены.
_KICKS: tuple[tuple[int, int], ...] = (
    (0, 0),
    (-1, 0),
    (1, 0),
    (0, -1),
    (-1, -1),
    (1, -1),
    (-2, 0),
    (2, 0),
    (0, 1),
)
# Палка длиной 4 у правого края требует сдвига на три колонки.
_STRAIGHT_KICKS: tuple[tuple[int, int], ...] = (
    (0, 0),
    (-1, 0),
    (1, 0),
    (-2, 0),
    (2, 0),
    (-3, 0),
    (3, 0),
    (0, -1),
    (0, 1),
    (-2, 1),
    (1, -1),
)


def rotate_cw(cells: tuple[tuple[int, int], ...]) -> tuple[tuple[int, int], ...]:
    """Повернуть клетки по часовой (Y вниз) и прижать результат к нулю."""

    turned = tuple((-y, x) for x, y in cells)
    min_x = min(x for x, _ in turned)
    min_y = min(y for _, y in turned)
    return tuple(sorted((x - min_x, y - min_y) for x, y in turned))


def _cycle(base: tuple[tuple[int, int], ...]) -> tuple[tuple[tuple[int, int], ...], ...]:
    states: list[tuple[tuple[int, int], ...]] = []
    current = tuple(sorted(base))
    for _ in range(4):
        if current in states:
            break
        states.append(current)
        current = rotate_cw(current)
    return tuple(states)


SHAPES: dict[str, tuple[tuple[tuple[int, int], ...], ...]] = {
    kind: _cycle(cells) for kind, cells in _BASES.items()
}


def kicks_for(kind: str) -> tuple[tuple[int, int], ...]:
    """Смещения якоря, которыми фигура пытается «вывернуться» из стены."""

    if kind == "I":
        return _STRAIGHT_KICKS
    return _KICKS


def spawn_anchor(kind: str, width: int) -> tuple[int, int]:
    """Верхняя точка появления: фигура стоит по центру, не вылезая влево."""

    cells = SHAPES[kind][0]
    min_x = min(x for x, _ in cells)
    max_x = max(x for x, _ in cells)
    piece_width = max_x - min_x + 1
    return (width - piece_width) // 2 - min_x, 0


@dataclass(frozen=True)
class Falling:
    """Падающая фигура: вид, номер позы и якорь на поле."""

    kind: str
    rotation: int
    x: int
    y: int

    def blocks(self) -> tuple[tuple[int, int], ...]:
        shape = SHAPES[self.kind][self.rotation]
        return tuple((self.x + dx, self.y + dy) for dx, dy in shape)

    def moved(self, *, dx: int = 0, dy: int = 0, rotation: int | None = None) -> Falling:
        return Falling(
            self.kind,
            self.rotation if rotation is None else rotation,
            self.x + dx,
            self.y + dy,
        )
