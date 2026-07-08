#!/usr/bin/env python3
"""
main.py — ncurses Tetris UI.

Displays the game board, handles keyboard input, runs the game loop.
Uses Python's built-in curses module (no global installs needed).
"""

import curses
import time
from tetris import TetrisGame, SHAPES, PIECE_TYPES, PIECE_COLOURS

# ── Colour pairs ─────────────────────────────────────────────────────────────

COLOUR_CYAN = 1
COLOUR_YELLOW = 2
COLOUR_PURPLE = 3
COLOUR_GREEN = 4
COLOUR_RED = 5
COLOUR_BLUE = 6
COLOUR_ORANGE = 7
COLOUR_GHOST = 8
COLOUR_BORDER = 9
COLOUR_TEXT = 10
COLOUR_BG = 11
COLOUR_HIGHLIGHT = 12

# Map piece colour IDs to ncurses colour pairs
PAIR_EMPTY = 0
PAIR_I = 1
PAIR_O = 2
PAIR_T = 3
PAIR_S = 4
PAIR_Z = 5
PAIR_J = 6
PAIR_L = 7
PAIR_GHOST = 8
PAIR_BORDER = 9
PAIR_TEXT = 10
PAIR_BG = 11
PAIR_HIGHLIGHT = 12


def init_colours() -> None:
    """Set up ncurses colour pairs."""
    if not curses.has_colors():
        return
    curses.start_color()
    curses.use_default_colors()

    # Define RGB colours using init_color if supported (terminals with 256+ colours)
    # Otherwise use the basic 8 colours.
    if curses.can_change_color():
        # Custom colours (approximate the classic Tetris palette)
        # I - Cyan
        curses.init_color(COLOUR_CYAN, 0, 1000, 1000)
        # O - Yellow
        curses.init_color(COLOUR_YELLOW, 1000, 1000, 0)
        # T - Purple
        curses.init_color(COLOUR_PURPLE, 800, 0, 1000)
        # S - Green
        curses.init_color(COLOUR_GREEN, 0, 800, 400)
        # Z - Red
        curses.init_color(COLOUR_RED, 1000, 0, 0)
        # J - Blue
        curses.init_color(COLOUR_BLUE, 0, 400, 1000)
        # L - Orange
        curses.init_color(COLOUR_ORANGE, 1000, 600, 0)
        # Ghost - dim white
        curses.init_color(COLOUR_GHOST, 400, 400, 400)
        # Border
        curses.init_color(COLOUR_BORDER, 600, 600, 600)
        # Highlight
        curses.init_color(COLOUR_HIGHLIGHT, 1000, 1000, 1000)
    else:
        # Map to default terminal colours: 0=black,1=red,2=green,3=yellow,
        # 4=blue,5=magenta,6=cyan,7=white
        pass

    # Init colour pairs (foreground, background)
    # For filled cells we use a coloured background with space
    curses.init_pair(PAIR_I, curses.COLOR_BLACK, COLOUR_CYAN)
    curses.init_pair(PAIR_O, curses.COLOR_BLACK, COLOUR_YELLOW)
    curses.init_pair(PAIR_T, curses.COLOR_BLACK, COLOUR_PURPLE)
    curses.init_pair(PAIR_S, curses.COLOR_BLACK, COLOUR_GREEN)
    curses.init_pair(PAIR_Z, curses.COLOR_BLACK, COLOUR_RED)
    curses.init_pair(PAIR_J, curses.COLOR_BLACK, COLOUR_BLUE)
    curses.init_pair(PAIR_L, curses.COLOR_BLACK, COLOUR_ORANGE)
    curses.init_pair(PAIR_GHOST, curses.COLOR_BLACK, COLOUR_GHOST)
    curses.init_pair(PAIR_BORDER, COLOUR_BORDER, -1)
    curses.init_pair(PAIR_TEXT, curses.COLOR_WHITE, -1)
    curses.init_pair(PAIR_BG, curses.COLOR_BLACK, -1)
    curses.init_pair(PAIR_HIGHLIGHT, COLOUR_HIGHLIGHT, -1)

    # If can't use custom colours, fall back to best-effort standard colours
    if not curses.can_change_color():
        # Map piece types to best standard colour pairs
        # pair number = colour number on black background
        curses.init_pair(PAIR_I, curses.COLOR_CYAN, curses.COLOR_BLACK)
        curses.init_pair(PAIR_O, curses.COLOR_YELLOW, curses.COLOR_BLACK)
        curses.init_pair(PAIR_T, curses.COLOR_MAGENTA, curses.COLOR_BLACK)
        curses.init_pair(PAIR_S, curses.COLOR_GREEN, curses.COLOR_BLACK)
        curses.init_pair(PAIR_Z, curses.COLOR_RED, curses.COLOR_BLACK)
        curses.init_pair(PAIR_J, curses.COLOR_BLUE, curses.COLOR_BLACK)
        curses.init_pair(PAIR_L, curses.COLOR_WHITE, curses.COLOR_BLACK)


def get_colour_pair(piece_type: str) -> int:
    mapping = {
        'I': PAIR_I, 'O': PAIR_O, 'T': PAIR_T,
        'S': PAIR_S, 'Z': PAIR_Z, 'J': PAIR_J, 'L': PAIR_L,
    }
    return mapping.get(piece_type, PAIR_TEXT)


# ── Drawing helpers ──────────────────────────────────────────────────────────

CELL_W = 2  # width of each cell in characters
CELL_H = 1  # height of each cell in lines


def draw_cell(win, y: int, x: int, colour_pair: int, ch: str = ' ') -> None:
    """Draw a single cell with background colour."""
    try:
        win.attron(curses.color_pair(colour_pair))
        for dx in range(CELL_W):
            win.addch(y, x + dx, ch)
        win.attroff(curses.color_pair(colour_pair))
    except curses.error:
        pass


def draw_board(win, game: TetrisGame, board_top: int, board_left: int) -> None:
    """Draw the visible portion of the game board."""
    from tetris import BOARD_WIDTH, BOARD_HEIGHT, BOARD_BUFFER

    # Draw grid background
    for r in range(BOARD_HEIGHT):
        for c in range(BOARD_WIDTH):
            y = board_top + r * CELL_H
            x = board_left + c * CELL_W
            draw_cell(win, y, x, PAIR_BG, '.')

    # Draw locked cells (visible area only)
    for r in range(BOARD_BUFFER, BOARD_BUFFER + BOARD_HEIGHT):
        for c in range(BOARD_WIDTH):
            cell = game.board[r][c]
            if cell != 0:
                # Map colour number back to piece type
                y = board_top + (r - BOARD_BUFFER) * CELL_H
                x = board_left + c * CELL_W
                # board stores colour index (1-7), directly usable as pair number
                draw_cell(win, y, x, cell, ' ')

    # Draw ghost piece
    if game.current and not game.game_over:
        ghost_attrs = curses.A_DIM | curses.color_pair(PAIR_GHOST)
        ghost_row = game.get_ghost_row()
        offsets = SHAPES[game.current.type][game.current.rotation]
        for dr, dc in offsets:
            r = ghost_row + dr
            c = game.current.col + dc
            board_r = r - BOARD_BUFFER
            if 0 <= board_r < BOARD_HEIGHT and 0 <= c < BOARD_WIDTH:
                y = board_top + board_r * CELL_H
                x = board_left + c * CELL_W
                try:
                    win.attron(ghost_attrs)
                    for dx in range(CELL_W):
                        win.addch(y, x + dx, ' ')
                    win.attroff(ghost_attrs)
                except curses.error:
                    pass

    # Draw current piece
    if game.current and not game.game_over:
        pair = get_colour_pair(game.current.type)
        attrs = curses.color_pair(pair)
        offsets = SHAPES[game.current.type][game.current.rotation]
        for dr, dc in offsets:
            r = game.current.row + dr
            c = game.current.col + dc
            board_r = r - BOARD_BUFFER
            if 0 <= board_r < BOARD_HEIGHT and 0 <= c < BOARD_WIDTH:
                y = board_top + board_r * CELL_H
                x = board_left + c * CELL_W
                try:
                    win.attron(attrs)
                    for dx in range(CELL_W):
                        win.addch(y, x + dx, ' ')
                    win.attroff(attrs)
                except curses.error:
                    pass

    # Draw board border
    try:
        border_attrs = curses.color_pair(PAIR_BORDER)
        # Top
        win.attron(border_attrs)
        win.addch(board_top - 1, board_left - 2, '┌')
        for c in range(BOARD_WIDTH * CELL_W):
            win.addch(board_top - 1, board_left - 1 + c, '─')
        win.addch(board_top - 1, board_left + BOARD_WIDTH * CELL_W, '┐')

        # Bottom
        win.addch(board_top + BOARD_HEIGHT * CELL_H, board_left - 2, '└')
        for c in range(BOARD_WIDTH * CELL_W):
            win.addch(board_top + BOARD_HEIGHT * CELL_H, board_left - 1 + c, '─')
        win.addch(board_top + BOARD_HEIGHT * CELL_H, board_left + BOARD_WIDTH * CELL_W, '┘')

        # Sides
        for r in range(BOARD_HEIGHT * CELL_H):
            win.addch(board_top + r, board_left - 2, '│')
            win.addch(board_top + r, board_left + BOARD_WIDTH * CELL_W, '│')

        win.attroff(border_attrs)
    except curses.error:
        pass


def draw_piece_mini(win, y: int, x: int, piece_type: str) -> None:
    """Draw a small preview of a piece (3x3 or 4x4 grid)."""
    if piece_type not in SHAPES:
        return
    pair = get_colour_pair(piece_type)
    offsets = SHAPES[piece_type][0]  # rotation 0

    # Find bounding box
    rows = max(dr for dr, _ in offsets) + 1
    cols = max(dc for _, dc in offsets) + 1

    # Draw with background
    for dr in range(rows):
        for dc in range(cols):
            cell_y = y + dr
            cell_x = x + dc * CELL_W
            if (dr, dc) in offsets:
                draw_cell(win, cell_y, cell_x, pair, ' ')
            else:
                draw_cell(win, cell_y, cell_x, PAIR_BG, '.')


def draw_panel(win, game: TetrisGame) -> None:
    """Draw sidebar panels (hold, next, score, controls)."""
    h, w = win.getmaxyx()
    board_right = 2 + 10 * CELL_W + 1  # left border + board + right border

    x = board_right + 3
    text_attrs = curses.color_pair(PAIR_TEXT)
    highlight_attrs = curses.A_BOLD | curses.color_pair(PAIR_TEXT)

    # ── Hold ──────────────────────────────────────────
    try:
        win.attron(highlight_attrs)
        win.addstr(1, x, "HOLD")
        win.attroff(highlight_attrs)
    except curses.error:
        pass

    if game.hold:
        draw_piece_mini(win, 3, x, game.hold.type)

    # ── Next ───────────────────────────────────────────
    try:
        win.attron(highlight_attrs)
        win.addstr(8, x, "NEXT")
        win.attroff(highlight_attrs)
    except curses.error:
        pass

    if game.next:
        draw_piece_mini(win, 10, x, game.next.type)

    # ── Stats ──────────────────────────────────────────
    stats_y = 16
    stats = [
        ("SCORE", f"{game.score:,}"),
        ("LEVEL", str(game.level)),
        ("LINES", str(game.lines_cleared)),
    ]
    for i, (label, value) in enumerate(stats):
        sy = stats_y + i * 2
        try:
            win.attron(highlight_attrs)
            win.addstr(sy, x, label)
            win.attroff(highlight_attrs)
            win.attron(text_attrs)
            win.addstr(sy + 1, x, value)
            win.attroff(text_attrs)
        except curses.error:
            pass

    # ── Controls ───────────────────────────────────────
    ctrl_y = stats_y + len(stats) * 2 + 2
    controls = [
        ("← →", "Move"),
        ("↑", "Rotate"),
        ("Z", "Rotate CCW"),
        ("↓", "Soft drop"),
        ("Space", "Hard drop"),
        ("C", "Hold"),
        ("P", "Pause"),
        ("Q", "Quit"),
    ]
    try:
        win.attron(highlight_attrs)
        win.addstr(ctrl_y, x, "CONTROLS")
        win.attroff(highlight_attrs)
    except curses.error:
        pass

    for i, (key, action) in enumerate(controls):
        cy = ctrl_y + 1 + i
        try:
            win.attron(text_attrs)
            win.addstr(cy, x, f"{key:7s} {action}")
            win.attroff(text_attrs)
        except curses.error:
            pass


def draw_game_over(stdscr, game: TetrisGame, board_top: int, board_left: int) -> None:
    """Draw a game over overlay."""
    from tetris import BOARD_WIDTH, BOARD_HEIGHT
    overlay_h = 7
    overlay_w = 28
    y0 = board_top + (BOARD_HEIGHT - overlay_h) // 2
    x0 = board_left + (BOARD_WIDTH * CELL_W - overlay_w) // 2

    try:
        # Semi-transparent effect (just a box with background)
        for dy in range(overlay_h):
            for dx in range(overlay_w):
                stdscr.addch(y0 + dy, x0 + dx, ' ', curses.color_pair(PAIR_BG))

        # Border
        stdscr.attron(curses.color_pair(PAIR_BORDER))
        stdscr.addch(y0, x0, '╔')
        for dx in range(1, overlay_w - 1):
            stdscr.addch(y0, x0 + dx, '═')
        stdscr.addch(y0, x0 + overlay_w - 1, '╗')

        for dy in range(1, overlay_h - 1):
            stdscr.addch(y0 + dy, x0, '║')
            stdscr.addch(y0 + dy, x0 + overlay_w - 1, '║')

        stdscr.addch(y0 + overlay_h - 1, x0, '╚')
        for dx in range(1, overlay_w - 1):
            stdscr.addch(y0 + overlay_h - 1, x0 + dx, '═')
        stdscr.addch(y0 + overlay_h - 1, x0 + overlay_w - 1, '╝')
        stdscr.attroff(curses.color_pair(PAIR_BORDER))

        # Text
        stdscr.attron(curses.A_BOLD | curses.color_pair(PAIR_TEXT))
        stdscr.addstr(y0 + 2, x0 + (overlay_w - 9) // 2, "GAME OVER")
        stdscr.attroff(curses.A_BOLD | curses.color_pair(PAIR_TEXT))

        stdscr.attron(curses.color_pair(PAIR_TEXT))
        score_str = f"Score: {game.score:,}"
        stdscr.addstr(y0 + 4, x0 + (overlay_w - len(score_str)) // 2, score_str)
        stdscr.addstr(y0 + 5, x0 + (overlay_w - 15) // 2, "Press R to restart")
        stdscr.attroff(curses.color_pair(PAIR_TEXT))
    except curses.error:
        pass


def draw_pause(stdscr, game: TetrisGame, board_top: int, board_left: int) -> None:
    """Draw a pause overlay."""
    from tetris import BOARD_WIDTH, BOARD_HEIGHT
    overlay_h = 5
    overlay_w = 24
    y0 = board_top + (BOARD_HEIGHT - overlay_h) // 2
    x0 = board_left + (BOARD_WIDTH * CELL_W - overlay_w) // 2

    try:
        for dy in range(overlay_h):
            for dx in range(overlay_w):
                stdscr.addch(y0 + dy, x0 + dx, ' ', curses.color_pair(PAIR_BG))

        stdscr.attron(curses.color_pair(PAIR_BORDER))
        stdscr.addch(y0, x0, '╔')
        for dx in range(1, overlay_w - 1):
            stdscr.addch(y0, x0 + dx, '═')
        stdscr.addch(y0, x0 + overlay_w - 1, '╗')

        for dy in range(1, overlay_h - 1):
            stdscr.addch(y0 + dy, x0, '║')
            stdscr.addch(y0 + dy, x0 + overlay_w - 1, '║')

        stdscr.addch(y0 + overlay_h - 1, x0, '╚')
        for dx in range(1, overlay_w - 1):
            stdscr.addch(y0 + overlay_h - 1, x0 + dx, '═')
        stdscr.addch(y0 + overlay_h - 1, x0 + overlay_w - 1, '╝')
        stdscr.attroff(curses.color_pair(PAIR_BORDER))

        stdscr.attron(curses.A_BOLD | curses.color_pair(PAIR_TEXT))
        stdscr.addstr(y0 + 2, x0 + (overlay_w - 5) // 2, "PAUSED")
        stdscr.attroff(curses.A_BOLD | curses.color_pair(PAIR_TEXT))
    except curses.error:
        pass


# ── Main game loop ───────────────────────────────────────────────────────────

FPS = 60
FRAME_TIME = 1.0 / FPS


def main(stdscr) -> None:
    curses.curs_set(0)          # Hide cursor
    curses.cbreak()             # Immediate input
    stdscr.keypad(True)         # Arrow keys
    stdscr.nodelay(True)        # Non-blocking getch
    stdscr.clear()

    # Set up terminal background
    stdscr.bkgd(' ', curses.color_pair(PAIR_BG))

    init_colours()

    game = TetrisGame()
    game.ensure_future()

    running = True
    paused = False
    first_frame = True

    while running:
        frame_start = time.perf_counter()

        # ── Input ────────────────────────────────────
        key = stdscr.getch()
        move = None
        if key != -1:
            if key == ord('q') or key == ord('Q'):
                break
            elif key == ord('p') or key == ord('P'):
                paused = not paused
            elif paused:
                pass  # ignore other input while paused
            elif key == ord('r') or key == ord('R'):
                if game.game_over:
                    game.reset()
                    game.ensure_future()
                    first_frame = True
            elif not game.game_over:
                if key == curses.KEY_LEFT or key == ord('h') or key == ord('H'):
                    move = 'left'
                elif key == curses.KEY_RIGHT or key == ord('l') or key == ord('L'):
                    move = 'right'
                elif key == curses.KEY_DOWN or key == ord('j') or key == ord('J'):
                    move = 'down'
                elif key == ord(' ') or key == ord('d') or key == ord('D'):
                    move = 'drop'
                elif key == curses.KEY_UP or key == ord('k') or key == ord('K'):
                    move = 'rotate_cw'
                elif key == ord('z') or key == ord('Z'):
                    move = 'rotate_ccw'
                elif key == ord('c') or key == ord('C'):
                    move = 'hold'

        # ── Tick game ───────────────────────────────
        if not paused and not game.game_over:
            game.tick(move)

        # ── Render ──────────────────────────────────
        stdscr.clear()

        # Calculate board position (centered)
        from tetris import BOARD_WIDTH, BOARD_HEIGHT
        board_left = 2
        board_top = 1

        draw_board(stdscr, game, board_top, board_left)
        if not game.game_over or first_frame:
            draw_panel(stdscr, game)
        if paused:
            draw_pause(stdscr, game, board_top, board_left)
        if game.game_over:
            draw_game_over(stdscr, game, board_top, board_left)

        stdscr.refresh()
        first_frame = False

        # ── Frame timing ────────────────────────────
        elapsed = time.perf_counter() - frame_start
        sleep_time = FRAME_TIME - elapsed
        if sleep_time > 0:
            time.sleep(sleep_time)


def run() -> None:
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
    finally:
        # Ensure terminal is restored
        curses.endwin()


if __name__ == '__main__':
    run()
