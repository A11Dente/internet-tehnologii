"""Правила Тетриса без экрана: фигуры, удары о стену, линии, очки, конец партии."""

from __future__ import annotations

import pytest

from tetris.board import Board
from tetris.session import (
    GameSession,
    drop_delay_ms,
    level_from_lines,
    points_for,
)
from tetris.tetromino import KINDS, SHAPES, Falling, rotate_cw, spawn_anchor
from tetris.view import frame_lines


def _connected(cells: tuple[tuple[int, int], ...]) -> bool:
    start = cells[0]
    seen = {start}
    stack = [start]
    lookup = set(cells)
    while stack:
        x, y = stack.pop()
        for nxt in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if nxt in lookup and nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return len(seen) == 4


def test_catalog_is_four_connected_cells() -> None:
    assert set(SHAPES) == set(KINDS)
    for kind, states in SHAPES.items():
        assert states, kind
        for state in states:
            assert len(state) == 4
            assert len(set(state)) == 4
            assert _connected(state)
            assert rotate_cw(state)


def test_square_does_not_change_when_rotated() -> None:
    session = GameSession(seed=1)
    session.piece = Falling("O", 0, 4, 2)
    assert session.rotate(True) is True
    assert session.piece == Falling("O", 0, 4, 2)


def test_straight_piece_kicks_off_the_right_wall() -> None:
    session = GameSession(seed=1)
    # Вертикальная палка в последней колонке. Горизонтальная поза влезает только со сдвигом.
    session.piece = Falling("I", 1, 9, 0)
    assert session.rotate(True) is True
    assert session.piece is not None
    assert session.piece.rotation == 0
    assert session.piece.x == 6
    assert all(0 <= x < 10 for x, _ in session.piece.blocks())


def test_rotation_blocked_when_every_kick_hits_a_stack() -> None:
    session = GameSession(seed=1)
    session.piece = Falling("T", 0, 3, 5)
    for y in range(session.board.height):
        for x in range(session.board.width):
            session.board.cells[y][x] = "Z"
    for x, y in session.piece.blocks():
        session.board.cells[y][x] = None
    assert session.rotate(True) is False
    assert session.piece is not None
    assert session.piece.rotation == 0


def test_shift_stops_at_the_wall() -> None:
    session = GameSession(seed=1)
    session.piece = Falling("O", 0, 0, 0)
    assert session.shift(-1) is False
    assert session.piece.x == 0
    assert session.shift(1) is True
    assert session.piece.x == 1


def test_bad_shift_is_a_caller_error() -> None:
    session = GameSession(seed=1)
    with pytest.raises(ValueError):
        session.shift(2)


def test_single_line_scores_and_raises_level() -> None:
    session = GameSession(seed=1, width=4, height=8)
    session.lines = 9
    session.piece = Falling("I", 0, 0, 7)
    assert session.tick() is False
    assert session.lines == 10
    assert session.level == 2
    assert session.score == 100


def test_four_lines_pay_more_than_four_singles() -> None:
    session = GameSession(seed=1, width=4, height=8)
    for y in range(4, 8):
        for x in range(1, 4):
            session.board.cells[y][x] = "B"
    session.piece = Falling("I", 1, 0, 4)
    session.tick()
    assert session.lines == 4
    assert session.score == 800
    assert points_for(1, 1) * 4 < points_for(4, 1)


def test_soft_and_hard_drop_scoring() -> None:
    session = GameSession(seed=3, width=6, height=10)
    session.piece = Falling("O", 0, 0, 0)
    assert session.soft_drop() is True
    assert session.score == 1
    assert session.piece is not None
    assert session.piece.y == 1
    session.hard_drop()
    # O высотой 2 на поле высотой 10: с y=1 до y=8 остаётся 7 рядов, по 2 очка.
    assert session.score == 1 + 7 * 2
    assert session.board.cells[9][0] == "O"
    assert session.board.cells[9][1] == "O"


def test_clear_full_rows_drops_what_was_above() -> None:
    board = Board(4, 4)
    board.cells[1][0] = "A"
    for x in range(4):
        board.cells[3][x] = "B"
    assert board.clear_full_rows() == 1
    assert board.cells[0] == [None, None, None, None]
    assert board.cells[2][0] == "A"
    assert all(cell is None for cell in board.cells[3])


def test_game_over_when_the_next_piece_has_no_room() -> None:
    session = GameSession(seed=2, width=10, height=20)
    assert session.piece is not None
    while session.board.fits(session.piece.moved(dy=1).blocks()):
        session.piece = session.piece.moved(dy=1)
    kind = session.upcoming
    anchor_x, anchor_y = spawn_anchor(kind, session.board.width)
    for x, y in Falling(kind, 0, anchor_x, anchor_y).blocks():
        if y >= 0:
            session.board.cells[y][x] = "X"
    session.tick()
    assert session.over is True
    assert session.piece is None
    assert session.shift(-1) is False
    assert session.hard_drop() is False


def test_tiny_board_is_rejected() -> None:
    with pytest.raises(ValueError):
        GameSession(width=3, height=20)


def test_level_and_delay_helpers() -> None:
    assert level_from_lines(0) == 1
    assert level_from_lines(10) == 2
    assert level_from_lines(25) == 3
    assert drop_delay_ms(1) > drop_delay_ms(5)
    assert drop_delay_ms(50) == 70
    assert points_for(0, 2, hard_rows=3) == 6


def test_frame_shows_score_and_active_piece() -> None:
    session = GameSession(seed=1)
    session.piece = Falling("T", 0, 3, 1)
    lines = frame_lines(session.snapshot(), paused=True)
    joined = "\n".join(lines)
    assert "счёт 0" in joined
    assert "TT" in joined
    assert "пауза" in joined
    assert "дальше:" in joined


def test_keyboard_map_does_not_open_a_screen() -> None:
    """Клавиши разбираются без curses-экрана: дисплей тестам не нужен."""

    import curses

    from tetris.tui import _apply_key

    session = GameSession(seed=1)
    moves: list[str] = []
    session.shift = lambda dx: moves.append(f"shift{dx}") or True  # type: ignore[method-assign]
    session.soft_drop = lambda: moves.append("soft") or True  # type: ignore[method-assign]
    session.rotate = lambda clockwise=True: moves.append(f"rot{clockwise}") or True  # type: ignore[method-assign]
    session.hard_drop = lambda: moves.append("hard") or True  # type: ignore[method-assign]
    session.tick = lambda: moves.append("tick") or False  # type: ignore[method-assign]

    _apply_key(curses, session, curses.KEY_LEFT)
    _apply_key(curses, session, curses.KEY_RIGHT)
    _apply_key(curses, session, curses.KEY_DOWN)
    _apply_key(curses, session, curses.KEY_UP)
    _apply_key(curses, session, ord("z"))
    _apply_key(curses, session, ord(" "))
    _apply_key(curses, session, -1)
    assert moves == ["shift-1", "shift1", "soft", "rotTrue", "rotFalse", "hard", "tick"]


def test_broken_frame_raises() -> None:
    view = {
        "width": 1,
        "height": 1,
        "cells": [["?"]],
        "score": 0,
        "lines": 0,
        "level": 1,
        "next": None,
        "active": "?",
        "over": False,
    }
    with pytest.raises(KeyError):
        frame_lines(view)  # type: ignore[arg-type]
