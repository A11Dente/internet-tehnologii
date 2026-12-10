"""Тетрис для курса «Интернет технологии».

Логика поля и фигур не зависит от экрана: терминал только рисует снимок партии.
Запуск из корня проекта: ``python -m tetris``.
"""

from tetris.logging_setup import configure_logging
from tetris.session import GameSession

__all__ = ["GameSession", "configure_logging"]
__version__ = "1.0.0"
