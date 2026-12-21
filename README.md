# Wild Serpent

Wild Serpent is a browser-based Snake game set in a stone maze. Collect apples
to grow and score points while avoiding the walls and your own body. The game
also includes an optional terminal version.

## Requirements

- A modern web browser for the browser game
- Python 3 for the local web server, terminal game, or asset generator
- No third-party packages are required

## Run the browser game

From the repository root, start a local web server:

```bash
python3 -m http.server 8000
```

Open <http://localhost:8000> in your browser. You can also open `index.html`
directly, though using a local server is recommended.

## Controls

| Action | Keys |
| --- | --- |
| Move | Arrow keys or W/A/S/D |
| Pause or resume | P |
| Restart | R |
| Start or resume | Space or Enter |

The best score is saved in the browser's local storage. The snake speeds up as
you collect apples.

## Terminal version

Run the optional curses-based game in a Unix-like terminal:

```bash
python3 snake.py
```

Use the arrow keys or W/A/S/D to move, P to pause, and Q to quit. The terminal
must be at least 32 columns wide and 12 rows high.

## Regenerate image assets

The game's PNG sprites are included in `assets/`. To regenerate them using
Python's standard library:

```bash
python3 generate_assets.py
```

## Repository contents

```text
.
├── .gitignore
├── README.md
├── assets/                  # Ground, wall, apple, and snake sprites
├── game.js                  # Browser game logic and rendering
├── generate_assets.py       # Standard-library PNG asset generator
├── index.html               # Browser game entry point
├── snake.py                 # Optional curses terminal game
└── style.css                # Browser game styles
```
