"""Unit tests for tetris.py game logic — uses built-in unittest (no pytest needed)."""

import unittest
from tetris import (
    TetrisGame, Piece, SHAPES, PIECE_TYPES,
    BOARD_WIDTH, BOARD_HEIGHT, BOARD_BUFFER,
    score_for_lines, gravity_interval,
)


class TestTetrisGame(unittest.TestCase):

    def test_initial_state(self):
        """Game starts with correct empty board and stats."""
        g = TetrisGame()
        self.assertEqual(g.score, 0)
        self.assertEqual(g.level, 0)
        self.assertEqual(g.lines_cleared, 0)
        self.assertFalse(g.game_over)
        self.assertIsNotNone(g.current)
        self.assertIsNone(g.hold)

        # Board should be empty
        for r in range(BOARD_HEIGHT + BOARD_BUFFER):
            for c in range(BOARD_WIDTH):
                self.assertEqual(g.board[r][c], 0)

    def test_all_piece_types(self):
        """All 7 piece types can be spawned."""
        for ptype in PIECE_TYPES:
            g = TetrisGame()
            g.current = Piece(ptype, row=BOARD_BUFFER, col=BOARD_WIDTH // 2 - 2)
            self.assertEqual(g.current.type, ptype)
            self.assertEqual(len(g.current.cells), 4)  # each piece has 4 cells

    def test_move_left(self):
        g = TetrisGame()
        col = g.current.col
        g.move_left()
        self.assertEqual(g.current.col, col - 1)

    def test_move_right(self):
        g = TetrisGame()
        col = g.current.col
        g.move_right()
        self.assertEqual(g.current.col, col + 1)

    def test_move_down(self):
        g = TetrisGame()
        row = g.current.row
        g.move_down()
        self.assertEqual(g.current.row, row + 1)

    def test_hard_drop_locks(self):
        """Hard drop should lock the piece into the board."""
        g = TetrisGame()
        current_type = g.current.type
        g.hard_drop()
        # Piece is locked — current is None until spawn_piece() is called by tick()
        self.assertIsNone(g.current)
        # There should be cells on the board matching the dropped piece
        colour = current_type  # PIECE_COLOURS maps by type index, board stores colour num
        # Actually board stores PIECE_COLOURS value (1-7), let's just check cells exist
        filled = sum(1 for r in range(BOARD_HEIGHT + BOARD_BUFFER)
                     for c in range(BOARD_WIDTH) if g.board[r][c] != 0)
        self.assertGreaterEqual(filled, 4)

    def test_rotation(self):
        """Rotation should succeed for non-O pieces."""
        g = TetrisGame()
        if g.current.type != 'O':
            result = g.rotate_cw()
            self.assertTrue(result)

    def test_hold(self):
        """Hold should swap current with hold piece."""
        g = TetrisGame()
        current_type = g.current.type
        self.assertIsNone(g.hold)

        g.hold_piece()
        self.assertIsNotNone(g.hold)
        self.assertEqual(g.hold.type, current_type)
        self.assertIsNotNone(g.current)

    def test_line_clearing(self):
        """Completing a row should clear it."""
        g = TetrisGame()
        board_bottom = BOARD_HEIGHT + BOARD_BUFFER - 1
        # Fill the bottom row completely
        colour = 1
        for c in range(BOARD_WIDTH):
            g.board[board_bottom][c] = colour
        # Fill second-last row partially so it doesn't clear
        g.board[board_bottom - 1][0] = colour

        lines = g._clear_lines()
        self.assertEqual(lines, 1)

        # The cleared row is replaced by an empty row at the top;
        # the bottom row now has the partially-filled row that shifted down.
        # Board dimensions haven't changed.
        self.assertEqual(g.board[0][0], 0)  # top row is now empty (new row)
        self.assertEqual(g.board[board_bottom][0], colour)  # bottom row shifted down

    def test_line_clearing_four_lines(self):
        """Clear 4 lines at once (Tetris)."""
        g = TetrisGame()
        colour = 1
        for r in range(BOARD_HEIGHT + BOARD_BUFFER - 4, BOARD_HEIGHT + BOARD_BUFFER):
            for c in range(BOARD_WIDTH):
                g.board[r][c] = colour

        lines = g._clear_lines()
        self.assertEqual(lines, 4)

    def test_scoring(self):
        """Verify classic scoring formula."""
        self.assertEqual(score_for_lines(0, 0), 0)
        self.assertEqual(score_for_lines(1, 0), 40)
        self.assertEqual(score_for_lines(2, 0), 100)
        self.assertEqual(score_for_lines(3, 0), 300)
        self.assertEqual(score_for_lines(4, 0), 1200)
        self.assertEqual(score_for_lines(1, 1), 80)    # 40 * (1+1)
        self.assertEqual(score_for_lines(4, 5), 7200)  # 1200 * (5+1)

    def test_gravity_interval(self):
        """Gravity interval should decrease with level."""
        self.assertGreater(gravity_interval(0), gravity_interval(5))

    def test_game_over(self):
        """Game over when pieces stack to the top."""
        g = TetrisGame()
        # Fill the visible area entirely
        colour = 1
        for r in range(BOARD_BUFFER, BOARD_BUFFER + BOARD_HEIGHT):
            for c in range(BOARD_WIDTH):
                g.board[r][c] = colour
        # Spawning should detect game over
        g.spawn_piece()
        self.assertTrue(g.game_over)

    def test_bag_randomiser(self):
        """The 7-bag should contain each piece exactly once per cycle."""
        g = TetrisGame()
        # Draw 7 pieces
        drawn = []
        for _ in range(7):
            if g.current:
                drawn.append(g.current.type)
            g._lock_piece()
            g.spawn_piece()

        for ptype in PIECE_TYPES:
            self.assertIn(ptype, drawn)

    def test_ghost_row(self):
        """Ghost row should be below or at the current piece row."""
        g = TetrisGame()
        ghost = g.get_ghost_row()
        self.assertGreaterEqual(ghost, g.current.row)

    def test_collides_wall(self):
        """Piece should not be able to move past the left wall."""
        g = TetrisGame()
        # Move all the way left
        for _ in range(BOARD_WIDTH):
            if not g.move_left():
                break
        # Trying again should fail
        self.assertFalse(g.move_left())

    def test_next_piece_preview(self):
        """The next piece preview should show the piece after the current one."""
        g = TetrisGame()
        # Ensure next is set
        g.ensure_future()
        self.assertIsNotNone(g.next)
        self.assertNotEqual(g.current.type, g.next.type)

        # After locking current, the new current should be different from old next
        # (since we may have multiple bags mixed, this isn't a strict assertion)
        old_next_type = g.next.type
        g._lock_piece()
        g.spawn_piece()
        g.ensure_future()
        # next should now be set to the piece after the new current
        self.assertIsNotNone(g.next)


if __name__ == '__main__':
    unittest.main()
