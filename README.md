# Tetris

A classic Tetris implementation in Python using ncurses. No external dependencies needed — Python's standard library is all you need.

## How to Run

```bash
python3 main.py
```

Or with the Makefile:
```bash
make run
```

## Controls

| Key | Action |
|-----|--------|
| ← / H | Move left |
| → / L | Move right |
| ↓ / J | Soft drop |
| ↑ / K | Rotate clockwise |
| Z | Rotate counter-clockwise |
| Space / D | Hard drop |
| C | Hold piece |
| P | Pause |
| R | Restart (after game over) |
| Q | Quit |

## Features

- **7-bag randomiser** — fair piece distribution
- **SRS wall kicks** — proper rotation behaviour (Super Rotation System)
- **Ghost piece** — shows where the piece will land
- **Hold piece** — store a piece for later
- **Next preview** — see the next piece coming
- **Scoring** — classic Tetris scoring (40/100/300/1200 × level)
- **Level progression** — speed increases every 10 lines
- **Pause menu**
- **Game over screen** with final score

## Architecture

- `tetris.py` — pure game logic (board, pieces, collision, scoring). No UI code.
- `main.py` — ncurses-based terminal UI. Handles display and input.

This separation means the game logic could be reused with a different UI (e.g. a web interface).

## Running Tests

```bash
python3 -m pytest test_tetris.py -v
```
