# Wild Serpent (Snake Game)

A browser-based snake game with a stone-maze board and custom-generated pixel-art style assets (grass, walls, apple, and snake sprites).

## Features

- Smooth canvas gameplay with keyboard controls
- Maze obstacles and collision detection
- Score, best score (saved in browser `localStorage`), and level/speed progression
- Included terminal snake version (`snake.py`)
- Script to regenerate game assets (`generate_assets.py`)

## Project Structure

```text
.
├── assets/               # Game sprites (PNG)
├── game.js               # Browser game logic
├── generate_assets.py    # Asset generation script (Pillow)
├── index.html            # Game entry point
├── snake.py              # Terminal (curses) version
├── style.css             # UI styling
└── README.md
```

## Run the Browser Game

### Option 1: Open directly

Open `index.html` in your browser.

### Option 2: Run a local server (recommended)

```bash
python3 -m http.server 8000
```

Then visit `http://localhost:8000`.

## Controls

- `Arrow Keys` / `WASD`: Move
- `P`: Pause / Resume
- `R`: Restart
- `Space` / `Enter`: Start / Resume

## Run the Terminal Version (optional)

```bash
python3 snake.py
```

> Note: `snake.py` uses `curses` and works best in a Unix-like terminal.

## Regenerate Assets (optional)

The included PNG assets are already generated. To regenerate them:

```bash
pip install pillow
python3 generate_assets.py
```

## Notes

- The snake speeds up as your score increases.
- Hitting a wall or yourself ends the run.
- Best score is stored locally in your browser.
