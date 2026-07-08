#!/usr/bin/env python3
"""
app.py — Streamlit frontend for Tetris.

Uses the pure game logic from tetris.py.  No changes to the core logic.

Run:  streamlit run app.py
"""

import time
import streamlit as st
from streamlit_autorefresh import st_autorefresh

from tetris import (
    TetrisGame,
    BOARD_WIDTH,
    BOARD_HEIGHT,
    BOARD_BUFFER,
    SHAPES,
    PIECE_COLOURS,
)

# ── Page config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Tetris",
    layout="centered",
    page_icon="🎮",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────

st.markdown(
    """
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    .game-board {
        display: inline-grid;
        grid-template-columns: repeat(10, 28px);
        gap: 1px;
        background: #0a0a1a;
        padding: 4px;
        border-radius: 8px;
        border: 2px solid #2a2a4a;
        box-shadow: 0 0 24px rgba(0, 180, 255, 0.08);
    }
    .cell {
        width: 28px;
        height: 28px;
        border-radius: 3px;
        transition: background-color 0.06s;
    }
    .mini-grid {
        display: inline-grid;
        gap: 1px;
    }
    .mini-cell {
        width: 18px;
        height: 18px;
        border-radius: 2px;
    }
    .stButton > button {
        width: 100%;
        border-radius: 8px;
        font-size: 1.05rem;
        padding: 0.4rem 0.2rem;
        border: 1px solid #333;
        transition: all 0.15s;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 2px 8px rgba(0, 180, 255, 0.15);
    }
    div[data-testid="metric-container"] {
        background: #111827;
        border-radius: 8px;
        padding: 8px 12px;
        border: 1px solid #1f2937;
    }
    .game-over-overlay {
        text-align: center;
        padding: 2rem;
        border-radius: 12px;
        background: linear-gradient(135deg, #1a1a2e, #16213e);
        border: 2px solid #ff1744;
    }
</style>
""",
    unsafe_allow_html=True,
)

# ── Colour palette ───────────────────────────────────────────────────────────

# -1 = ghost,  0 = empty,  1-7 = piece colours (same order as PIECE_COLOURS)
CELL_COLORS = {
    -1: "#2a3a5e",
    0: "#16213e",
    1: "#00d4ff",  # I  cyan
    2: "#ffe100",  # O  yellow
    3: "#b710e0",  # T  purple
    4: "#00e676",  # S  green
    5: "#ff1744",  # Z  red
    6: "#2979ff",  # J  blue
    7: "#ff9100",  # L  orange
}

CELL_SIZE = 28
MINI_CELL = 18

# ── Session state ───────────────────────────────────────────────────────────

if "game" not in st.session_state:
    g = TetrisGame()
    g.ensure_future()
    st.session_state.game = g
    st.session_state.paused = False
    st.session_state.last_tick = 0.0

game: TetrisGame = st.session_state.game

# ── Rendering helpers ───────────────────────────────────────────────────────

def _build_grid() -> list[list[int]]:
    """Produce a BOARD_HEIGHT x BOARD_WIDTH grid of colour codes.

    Order of application (last wins):  locked cells → ghost → current piece.
    """
    grid = [[0] * BOARD_WIDTH for _ in range(BOARD_HEIGHT)]

    # Locked (visible portion)
    for r in range(BOARD_BUFFER, BOARD_BUFFER + BOARD_HEIGHT):
        for c in range(BOARD_WIDTH):
            v = game.board[r][c]
            if v:
                grid[r - BOARD_BUFFER][c] = v

    if game.current and not game.game_over:
        offsets = SHAPES[game.current.type][game.current.rotation]

        # Ghost piece
        ghost_row = game.get_ghost_row()
        for dr, dc in offsets:
            r = ghost_row + dr - BOARD_BUFFER
            c = game.current.col + dc
            if 0 <= r < BOARD_HEIGHT and 0 <= c < BOARD_WIDTH and grid[r][c] == 0:
                grid[r][c] = -1

        # Current piece on top
        colour = PIECE_COLOURS[game.current.type]
        for dr, dc in offsets:
            r = game.current.row + dr - BOARD_BUFFER
            c = game.current.col + dc
            if 0 <= r < BOARD_HEIGHT and 0 <= c < BOARD_WIDTH:
                grid[r][c] = colour

    return grid


def render_board() -> str:
    """Return the game board as an HTML grid."""
    grid = _build_grid()
    cells = []
    for row in grid:
        for v in row:
            bg = CELL_COLORS.get(v, CELL_COLORS[0])
            cells.append(f'<div class="cell" style="background:{bg};"></div>')
    return f'<div class="game-board">{"".join(cells)}</div>'


def render_mini(piece_type: str | None) -> str:
    """Return a mini piece preview as an HTML grid."""
    if piece_type is None:
        return '<div style="height:40px;"></div>'

    offsets = SHAPES[piece_type][0]
    colour = PIECE_COLOURS[piece_type]
    min_r = min(r for r, _ in offsets)
    max_r = max(r for r, _ in offsets)
    min_c = min(c for _, c in offsets)
    max_c = max(c for _, c in offsets)
    w = max_c - min_c + 1
    h = max_r - min_r + 1

    cells = []
    for r in range(h):
        for c in range(w):
            filled = (r + min_r, c + min_c) in offsets
            bg = CELL_COLORS[colour] if filled else "transparent"
            cells.append(f'<div class="mini-cell" style="background:{bg};"></div>')
    return f'<div class="mini-grid" style="grid-template-columns:repeat({w},{MINI_CELL}px);">{"".join(cells)}</div>'


# ── Auto-refresh (gravity loop) ──────────────────────────────────────────────

if not game.game_over and not st.session_state.paused:
    st_autorefresh(interval=250, key="gravity")

# ── Sidebar ──────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("# 🎮 Tetris")
    st.caption("A classic Tetris clone — powered by Streamlit")
    st.divider()

    c1, c2 = st.columns(2)
    with c1:
        st.metric("Score", f"{game.score:,}")
    with c2:
        st.metric("Level", game.level)
    st.metric("Lines", game.lines_cleared)

    st.divider()

    st.markdown("**📦 HOLD**")
    st.markdown(render_mini(game.hold.type if game.hold else None),
                unsafe_allow_html=True)

    st.markdown("**🔮 NEXT**")
    st.markdown(render_mini(game.next.type if game.next else None),
                unsafe_allow_html=True)

    st.divider()

    st.markdown("**⌨️ CONTROLS**")
    st.markdown(
        """
- ⬅️ ➡️  Move
- ⬇️  Soft drop / speed up
- 🔄  Rotate CW
- ↩️  Rotate CCW
- ⏬  Hard drop
- 📦  Hold piece
- ⏸️  Pause / Resume
"""
    )

# ── Main area ────────────────────────────────────────────────────────────────

st.markdown("## 🎮 Tetris")

# ── Game over ────────────────────────────────────────────────────────────

if game.game_over:
    st.markdown(
        f"""
<div class="game-over-overlay">
    <h2 style="color:#ff1744;margin:0;">💀 GAME OVER</h2>
    <p style="color:#ccc;font-size:1.2rem;">Final Score: <strong>{game.score:,}</strong></p>
    <p style="color:#888;">Level {game.level} · {game.lines_cleared} lines</p>
</div>
""",
        unsafe_allow_html=True,
    )
    if st.button("🔄 Play Again", type="primary", use_container_width=True):
        new = TetrisGame()
        new.ensure_future()
        st.session_state.game = new
        st.session_state.paused = False
        st.session_state.last_tick = 0.0
        st.rerun()

# ── Playing state ────────────────────────────────────────────────────────
else:
    # Board
    st.markdown(render_board(), unsafe_allow_html=True)

    # Pause banner
    if st.session_state.paused:
        st.info("⏸️ **PAUSED** — click Resume to continue")

    st.markdown("---")

    # ── Timing guard ─────────────────────────────────────────────────
    now = time.time()
    MIN_TICK_INTERVAL = 0.12  # seconds between ticks
    can_tick = (now - st.session_state.last_tick) >= MIN_TICK_INTERVAL

    move: str | None = None

    # ── Row 1: movement & rotation ───────────────────────────────────
    r1 = st.columns(6)
    with r1[0]:
        if st.button("⬅️", key="b_left", use_container_width=True):
            move = "left"
    with r1[1]:
        if st.button("➡️", key="b_right", use_container_width=True):
            move = "right"
    with r1[2]:
        if st.button("⬇️", key="b_down", use_container_width=True):
            move = "down"
    with r1[3]:
        if st.button("🔄 CW", key="b_cw", use_container_width=True):
            move = "rotate_cw"
    with r1[4]:
        if st.button("↩️ CCW", key="b_ccw", use_container_width=True):
            move = "rotate_ccw"
    with r1[5]:
        if st.button("⏬ Drop", key="b_drop", use_container_width=True,
                     type="primary"):
            move = "drop"

    # ── Row 2: hold & pause ──────────────────────────────────────────
    r2 = st.columns(2)
    with r2[0]:
        if st.button("📦 Hold", key="b_hold", use_container_width=True):
            move = "hold"
    with r2[1]:
        label = "⏸️ Pause" if not st.session_state.paused else "▶️ Resume"
        if st.button(label, key="b_pause", use_container_width=True):
            st.session_state.paused = not st.session_state.paused
            st.rerun()

    # ── Game tick ────────────────────────────────────────────────────
    if move is not None and not st.session_state.paused:
        # Button move – highest priority
        game.tick(move)
        st.session_state.last_tick = now
    elif can_tick and not st.session_state.paused and not game.game_over:
        # Auto gravity tick
        game.tick()
        st.session_state.last_tick = now
