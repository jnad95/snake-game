#!/usr/bin/env python3
import curses
import random
from collections import deque


def place_food(height, width, snake):
    empty = [(y, x) for y in range(1, height - 1) for x in range(1, width - 1) if (y, x) not in snake]
    if not empty:
        return None
    return random.choice(empty)


def draw(screen, snake, food, score, paused=False):
    screen.erase()
    height, width = screen.getmaxyx()
    screen.border()

    title = " SNAKE "
    status = f" Score: {score}  |  Arrows/WASD move  |  P pause  |  Q quit "
    screen.addnstr(0, max(2, (width - len(title)) // 2), title, width - 4)
    screen.addnstr(height - 1, 2, status, max(0, width - 4))

    if food is not None:
        fy, fx = food
        if 0 < fy < height - 1 and 0 < fx < width - 1:
            screen.addch(fy, fx, "*")

    for i, (y, x) in enumerate(snake):
        if 0 < y < height - 1 and 0 < x < width - 1:
            ch = "@" if i == 0 else "o"
            screen.addch(y, x, ch)

    if paused:
        msg = " PAUSED "
        screen.addnstr(height // 2, max(2, (width - len(msg)) // 2), msg, width - 4)

    screen.refresh()


def game_over(screen, score, won=False):
    screen.nodelay(False)
    height, width = screen.getmaxyx()
    title = " YOU WIN " if won else " GAME OVER "
    lines = [
        title,
        f" Final score: {score} ",
        " Press R to play again or Q to quit ",
    ]
    screen.erase()
    screen.border()
    start_y = height // 2 - len(lines) // 2
    for i, line in enumerate(lines):
        screen.addnstr(start_y + i, max(2, (width - len(line)) // 2), line, width - 4)
    screen.refresh()
    while True:
        key = screen.getch()
        if key in (ord("q"), ord("Q")):
            return False
        if key in (ord("r"), ord("R")):
            return True


def play(screen):
    curses.curs_set(0)
    screen.nodelay(True)
    screen.timeout(120)

    height, width = screen.getmaxyx()
    min_h, min_w = 12, 32
    if height < min_h or width < min_w:
        screen.nodelay(False)
        screen.erase()
        msg = f"Terminal too small ({width}x{height}). Need at least {min_w}x{min_h}."
        screen.addnstr(0, 0, msg[: max(0, width - 1)])
        screen.addnstr(1, 0, "Press any key to exit."[: max(0, width - 1)])
        screen.refresh()
        screen.getch()
        return False

    start_y, start_x = height // 2, width // 2
    snake = deque([(start_y, start_x - i) for i in range(3)])
    direction = (0, 1)
    pending_direction = direction
    score = 0
    food = place_food(height, width, snake)
    paused = False

    key_to_dir = {
        curses.KEY_UP: (-1, 0),
        curses.KEY_DOWN: (1, 0),
        curses.KEY_LEFT: (0, -1),
        curses.KEY_RIGHT: (0, 1),
        ord("w"): (-1, 0),
        ord("W"): (-1, 0),
        ord("s"): (1, 0),
        ord("S"): (1, 0),
        ord("a"): (0, -1),
        ord("A"): (0, -1),
        ord("d"): (0, 1),
        ord("D"): (0, 1),
    }

    while True:
        height, width = screen.getmaxyx()
        if height < min_h or width < min_w:
            screen.nodelay(False)
            screen.erase()
            msg = "Terminal resized too small. Press any key to exit."
            screen.addnstr(0, 0, msg[: max(0, width - 1)])
            screen.refresh()
            screen.getch()
            return False

        draw(screen, snake, food, score, paused=paused)

        try:
            key = screen.getch()
        except curses.error:
            key = -1

        if key in (ord("q"), ord("Q")):
            return False
        if key in (ord("p"), ord("P")):
            paused = not paused
            continue
        if key in key_to_dir:
            new_dir = key_to_dir[key]
            if (new_dir[0] != -direction[0] or new_dir[1] != -direction[1]):
                pending_direction = new_dir

        if paused:
            continue

        direction = pending_direction
        head_y, head_x = snake[0]
        dy, dx = direction
        new_head = (head_y + dy, head_x + dx)

        if (
            new_head[0] <= 0
            or new_head[0] >= height - 1
            or new_head[1] <= 0
            or new_head[1] >= width - 1
            or new_head in snake
        ):
            return game_over(screen, score, won=False)

        snake.appendleft(new_head)
        if food is not None and new_head == food:
            score += 1
            food = place_food(height, width, snake)
            if food is None:
                return game_over(screen, score, won=True)
            new_timeout = max(50, 120 - (score // 3) * 5)
            screen.timeout(new_timeout)
        else:
            snake.pop()


def main():
    while True:
        play_again = curses.wrapper(play)
        if not play_again:
            break


if __name__ == "__main__":
    main()
