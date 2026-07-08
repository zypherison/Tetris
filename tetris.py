"""
tetris.py — Pure Tetris game logic.

Contains all game state and rules with zero knowledge of the user interface.
Designed to be driven by any UI (ncurses, web, etc.).
"""

import random
from typing import Optional

# ── Constants ────────────────────────────────────────────────────────────────

BOARD_WIDTH = 10
BOARD_HEIGHT = 20
BOARD_BUFFER = 4  # rows above visible area for spawning

PIECE_TYPES = ['I', 'O', 'T', 'S', 'Z', 'J', 'L']

# Colours (1-7, 0 = empty)
PIECE_COLOURS: dict[str, int] = {
    'I': 1,  # cyan
    'O': 2,  # yellow
    'T': 3,  # purple
    'S': 4,  # green
    'Z': 5,  # red
    'J': 6,  # blue
    'L': 7,  # orange
}

# ── Shape data ───────────────────────────────────────────────────────────────
# Each piece has 4 rotations stored as a list of (row, col) offsets from the
# piece's anchor position.

SHAPES: dict[str, list[list[tuple[int, int]]]] = {
    'I': [
        [(0, 0), (0, 1), (0, 2), (0, 3)],  # 0
        [(0, 2), (1, 2), (2, 2), (3, 2)],  # R
        [(2, 0), (2, 1), (2, 2), (2, 3)],  # 2
        [(0, 1), (1, 1), (2, 1), (3, 1)],  # L
    ],
    'O': [
        [(0, 0), (0, 1), (1, 0), (1, 1)],  # all rotations identical
        [(0, 0), (0, 1), (1, 0), (1, 1)],
        [(0, 0), (0, 1), (1, 0), (1, 1)],
        [(0, 0), (0, 1), (1, 0), (1, 1)],
    ],
    'T': [
        [(0, 1), (1, 0), (1, 1), (1, 2)],   # 0  .X.
        [(0, 1), (1, 1), (1, 2), (2, 1)],   # R  XXX
        [(1, 0), (1, 1), (1, 2), (2, 1)],   # 2
        [(0, 1), (1, 0), (1, 1), (2, 1)],   # L
    ],
    'S': [
        [(0, 1), (0, 2), (1, 0), (1, 1)],   # 0  .XX
        [(0, 1), (1, 1), (1, 2), (2, 2)],   # R  XX.
        [(1, 1), (1, 2), (2, 0), (2, 1)],   # 2
        [(0, 0), (1, 0), (1, 1), (2, 1)],   # L
    ],
    'Z': [
        [(0, 0), (0, 1), (1, 1), (1, 2)],   # 0  XX.
        [(0, 2), (1, 1), (1, 2), (2, 1)],   # R  .XX
        [(1, 0), (1, 1), (2, 1), (2, 2)],   # 2
        [(0, 1), (1, 0), (1, 1), (2, 0)],   # L
    ],
    'J': [
        [(0, 0), (1, 0), (1, 1), (1, 2)],   # 0  X..
        [(0, 1), (0, 2), (1, 1), (2, 1)],   # R  XXX
        [(1, 0), (1, 1), (1, 2), (2, 2)],   # 2
        [(0, 1), (1, 1), (2, 0), (2, 1)],   # L
    ],
    'L': [
        [(0, 2), (1, 0), (1, 1), (1, 2)],   # 0  ..X
        [(0, 1), (1, 1), (2, 1), (2, 2)],   # R  XXX
        [(1, 0), (1, 1), (1, 2), (2, 0)],   # 2
        [(0, 0), (0, 1), (1, 1), (2, 1)],   # L
    ],
}

# ── SRS Wall-Kick data ──────────────────────────────────────────────────────
# Offsets are (∆col, ∆row) where positive ∆col = right, positive ∆row = down.

WALL_KICKS_JLSTZ: dict[tuple[int, int], list[tuple[int, int]]] = {
    (0, 1): [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],     # 0 → R
    (1, 0): [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],      # R → 0
    (1, 2): [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)],       # R → 2
    (2, 1): [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)],   # 2 → R
    (2, 3): [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],      # 2 → L
    (3, 2): [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],    # L → 2
    (3, 0): [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],    # L → 0
    (0, 3): [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],      # 0 → L
}

WALL_KICKS_I: dict[tuple[int, int], list[tuple[int, int]]] = {
    (0, 1): [(0, 0), (-2, 0), (1, 0), (-2, 1), (1, -2)],     # 0 → R
    (1, 0): [(0, 0), (2, 0), (-1, 0), (2, -1), (-1, 2)],     # R → 0
    (1, 2): [(0, 0), (-1, 0), (2, 0), (-1, -2), (2, 1)],     # R → 2
    (2, 1): [(0, 0), (1, 0), (-2, 0), (1, 2), (-2, -1)],     # 2 → R
    (2, 3): [(0, 0), (2, 0), (-1, 0), (2, -1), (-1, 2)],     # 2 → L
    (3, 2): [(0, 0), (-2, 0), (1, 0), (-2, 1), (1, -2)],     # L → 2
    (3, 0): [(0, 0), (1, 0), (-2, 0), (1, 2), (-2, -1)],     # L → 0
    (0, 3): [(0, 0), (-1, 0), (2, 0), (-1, -2), (2, 1)],     # 0 → L
}


# ── Scoring ──────────────────────────────────────────────────────────────────

def score_for_lines(lines_cleared: int, level: int) -> int:
    """Classic Tetris scoring."""
    multipliers = {0: 0, 1: 40, 2: 100, 3: 300, 4: 1200}
    return multipliers.get(lines_cleared, 0) * (level + 1)


def gravity_interval(level: int) -> int:
    """Return frames (at ~60 fps) between gravity ticks for a given level."""
    intervals = [48, 43, 38, 33, 28, 23, 18, 13, 8, 6, 5, 5, 5, 4, 4, 4, 3, 3, 3, 2]
    if level < len(intervals):
        return intervals[level]
    return 1


# ── Piece class ──────────────────────────────────────────────────────────────

class Piece:
    """A tetromino floating on the board."""

    def __init__(self, piece_type: str, row: int = 0, col: int = 0, rotation: int = 0):
        self.type = piece_type
        self.row = row
        self.col = col
        self.rotation = rotation  # 0, 1, 2, 3

    @property
    def cells(self) -> list[tuple[int, int]]:
        """Return absolute board coordinates of this piece's filled cells."""
        offsets = SHAPES[self.type][self.rotation]
        return [(self.row + dr, self.col + dc) for dr, dc in offsets]

    @property
    def colour(self) -> int:
        return PIECE_COLOURS[self.type]


# ── Game class ───────────────────────────────────────────────────────────────

class TetrisGame:
    """Holds all game state and exposes mutation methods for a UI to call."""

    def __init__(self):
        self.reset()

    def reset(self) -> None:
        """Start a fresh game."""
        self.board: list[list[int]] = [
            [0] * BOARD_WIDTH for _ in range(BOARD_HEIGHT + BOARD_BUFFER)
        ]
        self.score = 0
        self.level = 0
        self.lines_cleared = 0
        self.game_over = False

        self.current: Optional[Piece] = None
        self.next: Optional[Piece] = None
        self.hold: Optional[Piece] = None
        self.can_hold = True

        self.bag: list[str] = []
        self._fill_bag()

        self.spawn_piece()
        self.can_hold = True

        self.gravity_counter = 0
        self.lock_timer = 0

    # ── Bag randomiser ───────────────────────────────────────────────────

    def _fill_bag(self) -> None:
        """Add a new 7-bag to the queue."""
        bag = PIECE_TYPES[:]
        random.shuffle(bag)
        self.bag.extend(bag)

    def _pop_bag(self) -> str:
        if len(self.bag) < 7:
            self._fill_bag()
        return self.bag.pop(0)

    # ── Piece spawning ───────────────────────────────────────────────────

    def spawn_piece(self) -> None:
        """Spawn the next piece at the top. Consumes self.next if available."""
        if self.next is not None:
            ptype = self.next.type
            self.next = None
        else:
            ptype = self._pop_bag()
        self.current = Piece(ptype, row=BOARD_BUFFER - 1, col=BOARD_WIDTH // 2 - 2)

        if self._collides(self.current.cells):
            self.game_over = True

    def ensure_future(self) -> None:
        """Make sure next piece is known."""
        if self.next is None:
            ptype = self._pop_bag()
            self.next = Piece(ptype, row=BOARD_BUFFER - 1, col=BOARD_WIDTH // 2 - 2)

    # ── Collision ────────────────────────────────────────────────────────

    def _collides(self, cells: list[tuple[int, int]]) -> bool:
        for r, c in cells:
            if c < 0 or c >= BOARD_WIDTH:
                return True
            if r >= BOARD_HEIGHT + BOARD_BUFFER:
                return True
            if r < 0:
                continue
            if self.board[r][c] != 0:
                return True
        return False

    def _valid_cells(self, cells: list[tuple[int, int]]) -> bool:
        """Check whether a set of cells is valid (no collision, within bounds)."""
        for r, c in cells:
            if c < 0 or c >= BOARD_WIDTH:
                return False
            if r >= BOARD_HEIGHT + BOARD_BUFFER:
                return False
            if r < 0:
                continue
            if self.board[r][c] != 0:
                return False
        return True

    # ── Movement ─────────────────────────────────────────────────────────

    def move_left(self) -> bool:
        if self.current is None:
            return False
        new_cells = [(r, c - 1) for r, c in self.current.cells]
        if self._valid_cells(new_cells):
            self.current.col -= 1
            self.lock_timer = 0
            return True
        return False

    def move_right(self) -> bool:
        if self.current is None:
            return False
        new_cells = [(r, c + 1) for r, c in self.current.cells]
        if self._valid_cells(new_cells):
            self.current.col += 1
            self.lock_timer = 0
            return True
        return False

    def move_down(self) -> bool:
        """Move piece down one row. Returns True if it moved."""
        if self.current is None:
            return False
        new_cells = [(r + 1, c) for r, c in self.current.cells]
        if self._valid_cells(new_cells):
            self.current.row += 1
            self.lock_timer = 0
            return True
        return False

    def hard_drop(self) -> None:
        """Drop the piece instantly and lock it."""
        if self.current is None:
            return
        while True:
            new_cells = [(r + 1, c) for r, c in self.current.cells]
            if self._valid_cells(new_cells):
                self.current.row += 1
            else:
                break
        self._lock_piece()

    def get_ghost_row(self) -> int:
        """Return the row the current piece would land at if hard-dropped."""
        if self.current is None:
            return 0
        row = self.current.row
        while True:
            offsets = SHAPES[self.current.type][self.current.rotation]
            cells = [(row + 1 + dr, self.current.col + dc) for dr, dc in offsets]
            if self._valid_cells(cells):
                row += 1
            else:
                break
        return row

    # ── Rotation (with SRS wall kicks) ───────────────────────────────────

    def rotate_cw(self) -> bool:
        """Rotate clockwise. Returns True on success."""
        return self._rotate(1)

    def rotate_ccw(self) -> bool:
        """Rotate counter-clockwise. Returns True on success."""
        return self._rotate(-1)

    def _rotate(self, direction: int) -> bool:
        """Attempt rotation with SRS wall kicks. direction = 1 (CW) or -1 (CCW)."""
        if self.current is None or self.current.type == 'O':
            return False

        old_rot = self.current.rotation
        new_rot = (old_rot + direction) % 4

        kicks_table = WALL_KICKS_I if self.current.type == 'I' else WALL_KICKS_JLSTZ
        kick_key = (old_rot, new_rot)

        kicks = kicks_table.get(kick_key, [(0, 0)])

        for dc, dr in kicks:
            test_cells = [
                (self.current.row + dr + dro, self.current.col + dc + dco)
                for dro, dco in SHAPES[self.current.type][new_rot]
            ]
            if self._valid_cells(test_cells):
                self.current.rotation = new_rot
                self.current.row += dr
                self.current.col += dc
                self.lock_timer = 0
                return True
        return False

    # ── Hold ─────────────────────────────────────────────────────────────

    def hold_piece(self) -> None:
        """Swap current piece with hold piece (if allowed)."""
        if self.current is None or not self.can_hold:
            return
        self.can_hold = False
        current_type = self.current.type
        if self.hold is None:
            self.hold = Piece(current_type)
            self.spawn_piece()
        else:
            hold_type = self.hold.type
            self.hold = Piece(current_type)
            self.current = Piece(hold_type, row=BOARD_BUFFER - 1, col=BOARD_WIDTH // 2 - 2)
            if self._collides(self.current.cells):
                self.game_over = True

    # ── Lock & line clearing ─────────────────────────────────────────────

    def _lock_piece(self) -> None:
        """Lock the current piece into the board."""
        if self.current is None:
            return
        colour = PIECE_COLOURS[self.current.type]
        for r, c in self.current.cells:
            if 0 <= r < BOARD_HEIGHT + BOARD_BUFFER and 0 <= c < BOARD_WIDTH:
                self.board[r][c] = colour

        self.current = None

        cleared = self._clear_lines()
        if cleared:
            self.lines_cleared += cleared
            self.score += score_for_lines(cleared, self.level)
            self.level = self.lines_cleared // 10

    def _clear_lines(self) -> int:
        """Remove full rows and return the number removed."""
        new_board = [row for row in self.board if any(cell == 0 for cell in row)]
        cleared = (BOARD_HEIGHT + BOARD_BUFFER) - len(new_board)
        # Pad the top with empty rows
        for _ in range(cleared):
            new_board.insert(0, [0] * BOARD_WIDTH)
        self.board = new_board
        return cleared

    def _check_lock(self) -> bool:
        """If the piece cannot move down, increment lock timer and lock when ready."""
        if self.current is None:
            return False
        # Check if piece can still move down
        new_cells = [(r + 1, c) for r, c in self.current.cells]
        if not self._valid_cells(new_cells):
            self.lock_timer += 1
            if self.lock_timer >= 30:  # ~0.5 seconds at 60fps
                self._lock_piece()
                return True
        else:
            self.lock_timer = 0
        return False

    # ── Gravity tick ─────────────────────────────────────────────────────

    def tick(self, move: Optional[str] = None) -> bool:
        """
        Advance the game by one frame.

        *move* can be one of:
            'left', 'right', 'down', 'drop', 'rotate_cw', 'rotate_ccw', 'hold'
        or None for no input this frame.

        Returns True while the game is running, False when game over.
        """
        if self.game_over:
            return False

        # Ensure next-piece preview is populated (no-ops if already set)
        self.ensure_future()

        # Handle input move
        if move and self.current:
            if move == 'left':
                self.move_left()
            elif move == 'right':
                self.move_right()
            elif move == 'down':
                self.move_down()
            elif move == 'drop':
                self.hard_drop()
            elif move == 'rotate_cw':
                self.rotate_cw()
            elif move == 'rotate_ccw':
                self.rotate_ccw()
            elif move == 'hold':
                self.hold_piece()

        # Gravity
        if self.current and not self.game_over:
            self.gravity_counter += 1
            interval = gravity_interval(self.level)
            if self.gravity_counter >= interval:
                self.gravity_counter = 0
                self.move_down()

        # Lock delay
        if self.current and not self.game_over:
            self._check_lock()

        # If piece was locked, spawn the next one (consumes self.next)
        if self.current is None and not self.game_over:
            self.spawn_piece()
            self.can_hold = True

        return not self.game_over
