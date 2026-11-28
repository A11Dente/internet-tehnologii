import unittest
from tetriss import Tetris, WIDTH, HEIGHT


class TestTetris(unittest.TestCase):
    def setUp(self):
        self.game = Tetris()

    def test_initial_state(self):
        self.assertEqual(self.game.score, 0)
        self.assertFalse(self.game.game_over)
        self.assertEqual(len(self.game.board), HEIGHT)
        self.assertEqual(len(self.game.board[0]), WIDTH)

    def test_move_boundaries(self):
        for _ in range(WIDTH + 2):
            self.game.move(-1, 0)
        self.assertGreaterEqual(self.game.piece_x, 0)

        for _ in range(WIDTH + 2):
            self.game.move(1, 0)
        self.assertLess(self.game.piece_x, WIDTH)

    def test_clear_lines(self):
        self.game.board[HEIGHT - 1] = [1 for _ in range(WIDTH)]
        self.game.clear_lines()
        self.assertEqual(self.game.score, 100)
        self.assertEqual(self.game.board[HEIGHT - 1], [0 for _ in range(WIDTH)])

    def test_game_over(self):
        self.game.board[0] = [1 for _ in range(WIDTH)]
        self.game.board[1] = [1 for _ in range(WIDTH)]
        self.game.spawn_piece()
        self.assertTrue(self.game.game_over)


if __name__ == "__main__":
    unittest.main()
