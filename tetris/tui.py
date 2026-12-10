"""Терминальный интерфейс на curses. В тестах этот модуль не запускают.

Управление: стрелки, Z/X — поворот, пробел — сброс, P — пауза, Q — выход.
"""

from __future__ import annotations

import logging
from typing import Any

from tetris.session import GameSession, drop_delay_ms
from tetris.view import frame_lines

logger = logging.getLogger("tetris.tui")


def play(seed: int | None = None) -> None:
    """Открыть экран и крутить партию, пока игрок не нажмёт Q."""

    try:
        import curses as curses_mod
    except ImportError:
        logger.error("модуль curses недоступен. На Windows установите пакет windows-curses")
        raise SystemExit(1) from None

    session = GameSession(seed=seed)
    screen: Any = None
    try:
        screen = curses_mod.initscr()
        curses_mod.noecho()
        curses_mod.cbreak()
        screen.keypad(True)
        try:
            curses_mod.curs_set(0)
        except curses_mod.error:
            logger.warning("терминал не прячет курсор, игра продолжится как есть")
        _prepare_colors(curses_mod)
        _loop(curses_mod, screen, session)
    except SystemExit:
        raise
    except Exception:
        logger.error("сбой терминального интерфейса", exc_info=True)
        raise
    finally:
        if screen is not None:
            screen.keypad(False)
            curses_mod.nocbreak()
            curses_mod.echo()
            curses_mod.endwin()


def _prepare_colors(curses_mod: Any) -> None:
    if not curses_mod.has_colors():
        logger.warning("терминал без цвета, поле будет монохромным")
        return
    curses_mod.start_color()
    try:
        curses_mod.use_default_colors()
    except curses_mod.error:
        logger.warning("терминал не принял цвет фона, остаётся палитра по умолчанию")


def _loop(curses_mod: Any, screen: Any, session: GameSession) -> None:
    paused = False
    while True:
        waiting = paused or session.over
        screen.timeout(100_000 if waiting else drop_delay_ms(session.level))
        try:
            _draw(screen, session, paused)
        except Exception:
            logger.error("не удалось нарисовать кадр", exc_info=True)
            raise SystemExit(1) from None
        key = screen.getch()
        if key in (ord("q"), ord("Q")):
            logger.info("игрок вышел из партии")
            return
        if key in (ord("p"), ord("P")):
            paused = not paused
            logger.info("пауза: %s", "да" if paused else "нет")
            continue
        if paused or session.over or key == curses_mod.KEY_RESIZE:
            continue
        _apply_key(curses_mod, session, key)


def _apply_key(curses_mod: Any, session: GameSession, key: int) -> None:
    if key == -1:
        session.tick()
    elif key == curses_mod.KEY_LEFT:
        session.shift(-1)
    elif key == curses_mod.KEY_RIGHT:
        session.shift(1)
    elif key == curses_mod.KEY_DOWN:
        session.soft_drop()
    elif key in (curses_mod.KEY_UP, ord("x"), ord("X")):
        session.rotate(True)
    elif key in (ord("z"), ord("Z")):
        session.rotate(False)
    elif key == ord(" "):
        session.hard_drop()


def _draw(screen: Any, session: GameSession, paused: bool) -> None:
    lines = frame_lines(session.snapshot(), paused=paused)
    height, width = screen.getmaxyx()
    need_h = len(lines) + 1
    need_w = max(len(line) for line in lines) + 1
    if height < need_h or width < need_w:
        logger.error(
            "терминал %s×%s мал для поля, нужно хотя бы %s×%s",
            width,
            height,
            need_w,
            need_h,
        )
        raise SystemExit(1)
    screen.erase()
    for index, line in enumerate(lines):
        screen.addstr(index, 0, line)
    screen.addstr(len(lines), 0, "←→ сдвиг  ↑/X/Z поворот  ↓ мягко  пробел сброс  P пауза  Q выход")
    screen.refresh()
