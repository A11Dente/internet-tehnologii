"""Правила одной партии: очередь фигур, очки, уровни и конец игры.

Класс не рисует поле и не читает клавиатуру. Интерфейс вызывает методы
и забирает снимок через :meth:`GameSession.snapshot`.
"""

from __future__ import annotations

import logging
import random
from typing import TypedDict

from tetris.board import Board
from tetris.tetromino import KINDS, SHAPES, Falling, kicks_for, spawn_anchor

logger = logging.getLogger("tetris.session")

# Четыре линии сразу ценятся выше, чем четыре одиночных.
LINE_POINTS: dict[int, int] = {1: 100, 2: 250, 3: 450, 4: 800}
LINES_PER_LEVEL = 10
MIN_WIDTH = 4
MIN_HEIGHT = 8


class MatchView(TypedDict):
    """Снимок, который можно нарисовать без доступа к внутренностям партии."""

    width: int
    height: int
    cells: list[list[str | None]]
    score: int
    lines: int
    level: int
    next: str | None
    active: str | None
    over: bool


def points_for(cleared: int, level: int, hard_rows: int = 0) -> int:
    """Очки за сгоревшие линии и за жёсткий сброс (2 очка за каждый ряд)."""

    if cleared < 0 or level < 1 or hard_rows < 0:
        raise ValueError("некорректные параметры начисления")
    return LINE_POINTS.get(cleared, 0) * level + hard_rows * 2


def level_from_lines(lines: int) -> int:
    """Уровень начинается с 1 и растёт каждые десять снятых линий."""

    if lines < 0:
        raise ValueError("линии не бывают отрицательными")
    return 1 + lines // LINES_PER_LEVEL


def drop_delay_ms(level: int) -> int:
    """Пауза гравитации для терминала. Логике партии время не нужно."""

    safe = max(1, level)
    return max(70, 850 - (safe - 1) * 70)


class GameSession:
    """Одна партия. ``seed`` делает очередь фигур повторяемой в тестах."""

    def __init__(self, seed: int | None = None, width: int = 10, height: int = 20) -> None:
        if width < MIN_WIDTH or height < MIN_HEIGHT:
            logger.critical("поле %s×%s слишком мало для партии", width, height)
            raise ValueError("минимальный размер поля — 4×8")
        self.board = Board(width, height)
        self.rng = random.Random(seed)
        self.score = 0
        self.lines = 0
        self.level = 1
        self.over = False
        self.piece: Falling | None = None
        self._bag: list[str] = []
        self.upcoming = self._pull()
        logger.info("партия начата, поле %s×%s, уровень %s", width, height, self.level)
        self._spawn(self._pull())

    def shift(self, dx: int) -> bool:
        """Сдвинуть фигуру на одну колонку. Чужой dx — ошибка вызова, не ход."""

        if dx not in (-1, 1):
            logger.error("сдвиг вызван с dx=%s, допустимы только -1 и 1", dx)
            raise ValueError("сдвиг только на одну колонку влево или вправо")
        if not self._alive("сдвиг"):
            return False
        assert self.piece is not None
        moved = self.piece.moved(dx=dx)
        if not self.board.fits(moved.blocks()):
            logger.warning("сдвиг %s на %s заблокирован", self.piece.kind, dx)
            return False
        self.piece = moved
        logger.debug("сдвиг %s, x=%s", self.piece.kind, self.piece.x)
        return True

    def rotate(self, clockwise: bool = True) -> bool:
        """Повернуть фигуру. Если поза не влезает, пробуем стенные выталкивания."""

        if not self._alive("поворот"):
            return False
        assert self.piece is not None
        states = SHAPES[self.piece.kind]
        if len(states) == 1:
            logger.debug("фигура %s не меняется при повороте", self.piece.kind)
            return True
        step = 1 if clockwise else -1
        new_rotation = (self.piece.rotation + step) % len(states)
        for ox, oy in kicks_for(self.piece.kind):
            candidate = self.piece.moved(dx=ox, dy=oy, rotation=new_rotation)
            if self.board.fits(candidate.blocks()):
                self.piece = candidate
                logger.debug(
                    "поворот %s: состояние %s, поправка (%s, %s)",
                    candidate.kind,
                    candidate.rotation,
                    ox,
                    oy,
                )
                return True
        logger.warning("поворот %s заблокирован стеной или стопкой", self.piece.kind)
        return False

    def soft_drop(self) -> bool:
        """Опустить фигуру на один ряд и дать 1 очко. Фиксации здесь нет."""

        if not self._alive("мягкое падение"):
            return False
        assert self.piece is not None
        moved = self.piece.moved(dy=1)
        if not self.board.fits(moved.blocks()):
            logger.warning("мягкое падение %s упёрлось в препятствие", self.piece.kind)
            return False
        self.piece = moved
        self.score += 1
        logger.debug("мягкое падение %s, y=%s", self.piece.kind, self.piece.y)
        return True

    def tick(self) -> bool:
        """Шаг гравитации. Если ниже занято — фигура фиксируется."""

        if not self._alive("тик гравитации"):
            return False
        assert self.piece is not None
        moved = self.piece.moved(dy=1)
        if self.board.fits(moved.blocks()):
            self.piece = moved
            logger.debug("гравитация: %s опустилась на y=%s", self.piece.kind, self.piece.y)
            return True
        logger.debug("гравитация фиксирует %s", self.piece.kind)
        self._lock()
        return False

    def hard_drop(self) -> bool:
        """Уронить фигуру до упора. За каждый пройденный ряд — 2 очка."""

        if not self._alive("жёсткий сброс"):
            return False
        assert self.piece is not None
        rows = 0
        while True:
            moved = self.piece.moved(dy=1)
            if not self.board.fits(moved.blocks()):
                break
            self.piece = moved
            rows += 1
        logger.debug("жёсткий сброс %s на %s рядов", self.piece.kind, rows)
        self._lock(hard_rows=rows)
        return not self.over

    def snapshot(self) -> MatchView:
        """Копия сетки с наложенной падающей фигурой. Поле при этом не меняется."""

        cells = [row[:] for row in self.board.cells]
        if self.piece is not None:
            for x, y in self.piece.blocks():
                if 0 <= y < self.board.height and 0 <= x < self.board.width:
                    cells[y][x] = self.piece.kind
        return MatchView(
            width=self.board.width,
            height=self.board.height,
            cells=cells,
            score=self.score,
            lines=self.lines,
            level=self.level,
            next=self.upcoming,
            active=None if self.piece is None else self.piece.kind,
            over=self.over,
        )

    def _alive(self, action: str) -> bool:
        if self.over or self.piece is None:
            logger.warning("%s отклонён: партия уже завершена", action)
            return False
        return True

    def _pull(self) -> str:
        if not self._bag:
            self._bag = list(KINDS)
            self.rng.shuffle(self._bag)
            logger.debug("перемешан новый набор фигур: %s", " ".join(self._bag))
        return self._bag.pop()

    def _spawn(self, kind: str) -> None:
        x, y = spawn_anchor(kind, self.board.width)
        piece = Falling(kind, 0, x, y)
        if not self.board.fits(piece.blocks()):
            self.piece = None
            self.over = True
            logger.critical(
                "игра окончена: нет места для фигуры %s (счёт %s, линии %s, уровень %s)",
                kind,
                self.score,
                self.lines,
                self.level,
            )
            return
        self.piece = piece
        logger.debug("появилась фигура %s в точке (%s, %s)", kind, x, y)

    def _lock(self, hard_rows: int = 0) -> None:
        piece = self.piece
        if piece is None:
            return
        cleared = self.board.lock(piece.blocks(), piece.kind)
        gained = points_for(cleared, self.level, hard_rows)
        self.score += gained
        if cleared:
            self.lines += cleared
            logger.info(
                "снято линий: %s, начислено %s, всего линий %s, счёт %s",
                cleared,
                gained,
                self.lines,
                self.score,
            )
            new_level = level_from_lines(self.lines)
            if new_level != self.level:
                self.level = new_level
                logger.info("новый уровень: %s", self.level)
        else:
            logger.debug(
                "фигура %s встала без линий, жёсткий сброс %s рядов, счёт %s",
                piece.kind,
                hard_rows,
                self.score,
            )
        nxt = self.upcoming
        self.upcoming = self._pull()
        self._spawn(nxt)
