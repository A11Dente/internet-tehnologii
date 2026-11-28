import logging
import os
import random

# Включаем поддержку цветов в командной строке Windows (cmd)
os.system("")

# 1. НАСТРОЙКА ЛОГИРОВАНИЯ (все 5 уровней)
logger = logging.getLogger("TetrisGame")
logger.setLevel(logging.DEBUG)

formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

file_handler = logging.FileHandler("tetris.log", mode="w", encoding="utf-8")
file_handler.setLevel(logging.DEBUG)
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

# Настройки игрового поля
WIDTH = 10
HEIGHT = 15

# Коды цветов (ANSI) для терминала
RESET = "\033[0m"
COLORS = {
    1: "\033[96m",  # Голубой (I)
    2: "\033[93m",  # Жёлтый (O)
    3: "\033[95m",  # Фиолетовый (T)
    4: "\033[94m",  # Синий (J)
    5: "\033[91m",  # Красный (Z)
    6: "\033[92m",  # Зелёный (S)
    7: "\033[33m",  # Оранжевый (L)
}

# Фигуры (цифра внутри обозначает номер цвета)
SHAPES = [
    [[1, 1, 1, 1]],           # I - Голубая
    [[2, 2], [2, 2]],         # O - Жёлтая
    [[0, 3, 0], [3, 3, 3]],   # T - Фиолетовая
    [[4, 0, 0], [4, 4, 4]],   # J - Синяя
    [[5, 5, 0], [0, 5, 5]],   # Z - Красная
    [[0, 6, 6], [6, 6, 0]],   # S - Зелёная
    [[0, 0, 7], [7, 7, 7]],   # L - Оранжевая
]


class Tetris:
    def __init__(self):
        logger.info("Инициализация новой цветной игры Тетрис.")
        self.board = [[0 for _ in range(WIDTH)] for _ in range(HEIGHT)]
        self.score = 0
        self.game_over = False
        self.spawn_piece()

    def spawn_piece(self):
        # Копируем фигуру, чтобы не изменять шаблон при поворотах
        template = random.choice(SHAPES)
        self.current_piece = [row[:] for row in template]
        self.piece_x = WIDTH // 2 - len(self.current_piece[0]) // 2
        self.piece_y = 0
        logger.debug(f"Создана новая фигура на координатах X={self.piece_x}, Y={self.piece_y}.")

        if self.check_collision(self.current_piece, self.piece_x, self.piece_y):
            logger.critical("Невозможно разместить новую фигуру! Поле заполнено до верха. Game Over.")
            self.game_over = True

    def check_collision(self, piece, adj_x, adj_y):
        for y, row in enumerate(piece):
            for x, cell in enumerate(row):
                if cell != 0:
                    new_x = adj_x + x
                    new_y = adj_y + y
                    if new_x < 0 or new_x >= WIDTH or new_y >= HEIGHT:
                        return True
                    if new_y >= 0 and self.board[new_y][new_x] != 0:
                        return True
        return False

    def move(self, dx, dy):
        if not self.check_collision(self.current_piece, self.piece_x + dx, self.piece_y + dy):
            self.piece_x += dx
            self.piece_y += dy
            logger.debug(f"Фигура сдвинута на dx={dx}, dy={dy}. Новая позиция: ({self.piece_x}, {self.piece_y}).")
            return True
        else:
            if dx != 0:
                logger.warning(f"Попытка выхода за границы или столкновения при сдвиге по X ({dx}).")
            return False

    def rotate(self):
        # Поворот матрицы фигуры на 90 градусов по часовой стрелке
        rotated = [list(row) for row in zip(*self.current_piece[::-1])]
        if not self.check_collision(rotated, self.piece_x, self.piece_y):
            self.current_piece = rotated
            logger.debug("Фигура успешно повернута на 90 градусов.")
        else:
            logger.warning("Поворот фигуры невозможен из-за препятствия или стены.")

    def lock_piece(self):
        for y, row in enumerate(self.current_piece):
            for x, cell in enumerate(row):
                if cell != 0:
                    # Сохраняем номер цвета фигуры на игровом поле
                    self.board[self.piece_y + y][self.piece_x + x] = cell
        logger.info("Фигура зафиксирована на поле.")
        self.clear_lines()
        self.spawn_piece()

    def clear_lines(self):
        new_board = [row for row in self.board if not all(cell != 0 for cell in row)]
        lines_cleared = HEIGHT - len(new_board)
        if lines_cleared > 0:
            for _ in range(lines_cleared):
                new_board.insert(0, [0 for _ in range(WIDTH)])
            self.board = new_board
            self.score += lines_cleared * 100
            logger.info(f"Очищено линий: {lines_cleared}. Текущий счет: {self.score}.")

    def draw(self):
        os.system("cls" if os.name == "nt" else "clear")
        temp_board = [row[:] for row in self.board]
        for y, row in enumerate(self.current_piece):
            for x, cell in enumerate(row):
                if cell != 0 and 0 <= self.piece_y + y < HEIGHT:
                    temp_board[self.piece_y + y][self.piece_x + x] = cell

        print(f"Счет: {self.score} | Управление: A (влево), D (вправо), W (поворот), S (вниз), Q (выход)")
        print("+" + "-" * (WIDTH * 2) + "+")
        for row in temp_board:
            line = ""
            for cell in row:
                if cell == 0:
                    line += "  "
                else:
                    color_code = COLORS.get(cell, "")
                    line += f"{color_code}[]{RESET}"
            print(f"|{line}|")
        print("+" + "-" * (WIDTH * 2) + "+")


def main():
    logger.info("Запуск приложения.")
    game = Tetris()

    while not game.game_over:
        game.draw()
        command = input("Введите команду (a/d/w/s/q) и нажмите Enter: ").strip().lower()

        if command == "a":
            game.move(-1, 0)
        elif command == "d":
            game.move(1, 0)
        elif command == "w":
            game.rotate()
        elif command == "s":
            if not game.move(0, 1):
                game.lock_piece()
        elif command == "q":
            logger.info("Игрок вышел из игры добровольно.")
            break
        elif command == "":
            if not game.move(0, 1):
                game.lock_piece()
        else:
            logger.error(f"Неизвестная команда от пользователя: '{command}'.")

        # Автоматическое падение на 1 клетку после действия
        if command in ["a", "d", "w"]:
            if not game.move(0, 1):
                game.lock_piece()

    print(f"Игра окончена! Итоговый счет: {game.score}. Логи сохранены в tetris.log.")
    logger.info(f"Завершение работы программы. Финальный счет: {game.score}.")


if __name__ == "__main__":
    main()
