#!/usr/bin/env python3
import math
import os
import random
import struct
import zlib

random.seed(7)
ASSET_DIR = os.path.join(os.path.dirname(__file__), "assets")
os.makedirs(ASSET_DIR, exist_ok=True)


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(v)))


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(clamp(lerp(a, b, t)) for a, b in zip(c1, c2))


def write_png(path, w, h, pixels):
    # pixels: list of (r,g,b,a) length w*h
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter type 0
        for x in range(w):
            r, g, b, a = pixels[y * w + x]
            raw.extend([clamp(r), clamp(g), clamp(b), clamp(a)])

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    out = bytearray(b"\x89PNG\r\n\x1a\n")
    out.extend(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)))
    out.extend(chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
    out.extend(chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(out)


def blank(w, h, color=(0, 0, 0, 0)):
    return [color for _ in range(w * h)]


def set_px(px, w, h, x, y, color):
    if 0 <= x < w and 0 <= y < h:
        px[y * w + x] = color


def get_px(px, w, h, x, y):
    if 0 <= x < w and 0 <= y < h:
        return px[y * w + x]
    return (0, 0, 0, 0)


def blend_px(px, w, h, x, y, color):
    if not (0 <= x < w and 0 <= y < h):
        return
    br, bg, bb, ba = get_px(px, w, h, x, y)
    sr, sg, sb, sa = color
    sa_f = sa / 255.0
    ba_f = ba / 255.0
    out_a = sa_f + ba_f * (1 - sa_f)
    if out_a <= 0:
        set_px(px, w, h, x, y, (0, 0, 0, 0))
        return
    out_r = (sr * sa_f + br * ba_f * (1 - sa_f)) / out_a
    out_g = (sg * sa_f + bg * ba_f * (1 - sa_f)) / out_a
    out_b = (sb * sa_f + bb * ba_f * (1 - sa_f)) / out_a
    set_px(px, w, h, x, y, (clamp(out_r), clamp(out_g), clamp(out_b), clamp(out_a * 255)))


def fill_circle(px, w, h, cx, cy, r, color_fn):
    x0, x1 = int(cx - r - 1), int(cx + r + 1)
    y0, y1 = int(cy - r - 1), int(cy + r + 1)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx, dy = (x + 0.5 - cx) / r, (y + 0.5 - cy) / r
            d = math.sqrt(dx * dx + dy * dy)
            if d <= 1.0:
                c = color_fn(dx, dy, d)
                if c is not None:
                    blend_px(px, w, h, x, y, c)


def fill_ellipse(px, w, h, cx, cy, rx, ry, color_fn):
    x0, x1 = int(cx - rx - 1), int(cx + rx + 1)
    y0, y1 = int(cy - ry - 1), int(cy + ry + 1)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d = math.sqrt(dx * dx + dy * dy)
            if d <= 1.0:
                c = color_fn(dx, dy, d)
                if c is not None:
                    blend_px(px, w, h, x, y, c)


def draw_shadow(px, w, h, cx, cy, rx, ry, alpha=90):
    fill_ellipse(px, w, h, cx, cy, rx, ry, lambda dx, dy, d: (10, 10, 10, clamp(alpha * (1 - d * d))))


def make_ground():
    w = h = 64
    px = blank(w, h)
    for y in range(h):
        for x in range(w):
            base = (34, 86, 38, 255)
            n = math.sin(x * 0.35) * 6 + math.cos(y * 0.4) * 6 + math.sin((x + y) * 0.18) * 4
            n += (random.random() - 0.5) * 18
            r = clamp(base[0] + n * 0.5)
            g = clamp(base[1] + n)
            b = clamp(base[2] + n * 0.4)
            # subtle blades
            if (x * 7 + y * 13) % 17 == 0:
                g = clamp(g + 18)
            px[y * w + x] = (r, g, b, 255)
    # small pebbles
    for _ in range(18):
        x, y = random.randint(2, w - 3), random.randint(2, h - 3)
        shade = random.randint(90, 130)
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                if dx * dx + dy * dy <= 2:
                    set_px(px, w, h, x + dx, y + dy, (shade, shade - 5, shade - 10, 255))
    write_png(os.path.join(ASSET_DIR, "ground.png"), w, h, px)


def make_wall():
    w = h = 64
    px = blank(w, h)
    mortar = (78, 74, 70, 255)
    for y in range(h):
        for x in range(w):
            v = 95 + (random.random() - 0.5) * 18
            px[y * w + x] = (clamp(v + 6), clamp(v), clamp(v - 4), 255)
    # stones
    rows = [0, 16, 32, 48, 64]
    for i in range(len(rows) - 1):
        y0, y1 = rows[i], rows[i + 1]
        offset = 0 if i % 2 == 0 else 16
        x = -offset
        while x < w:
            bw = random.choice([24, 28, 32])
            gap = 2
            # stone rect
            for yy in range(y0 + 1, y1 - 1):
                for xx in range(x + 1, x + bw - 1):
                    if 0 <= xx < w and 0 <= yy < h:
                        nx = (xx - x) / bw
                        ny = (yy - y0) / (y1 - y0)
                        base = 118 + (random.random() - 0.5) * 20
                        light = (1 - nx) * 18 + (1 - ny) * 18 - 18
                        # cracks/noise
                        n = math.sin(xx * 0.7 + yy * 0.3) * 3
                        col = (clamp(base + light + n + 8), clamp(base + light + n + 2), clamp(base + light + n - 6), 255)
                        px[yy * w + xx] = col
            # bevel highlight/shadow
            for xx in range(max(0, x + 1), min(w, x + bw - 1)):
                for yy, a in [(y0 + 1, 35), (y1 - 2, -35)]:
                    if 0 <= yy < h:
                        r, g, b, aa = px[yy * w + xx]
                        px[yy * w + xx] = (clamp(r + a), clamp(g + a), clamp(b + a), aa)
            for yy in range(max(0, y0 + 1), min(h, y1 - 1)):
                for xx, a in [(x + 1, 30), (x + bw - 2, -30)]:
                    if 0 <= xx < w:
                        r, g, b, aa = px[yy * w + xx]
                        px[yy * w + xx] = (clamp(r + a), clamp(g + a), clamp(b + a), aa)
            # mortar lines
            for yy in range(y0, min(h, y1)):
                for xx in range(max(0, x), min(w, x + bw)):
                    if yy == y0 or yy == y1 - 1 or xx == x or xx == x + bw - 1:
                        px[yy * w + xx] = (clamp(mortar[0] + (random.random() - 0.5) * 10),
                                           clamp(mortar[1] + (random.random() - 0.5) * 10),
                                           clamp(mortar[2] + (random.random() - 0.5) * 10), 255)
            x += bw
    # moss
    for _ in range(90):
        x, y = random.randint(0, w - 1), random.randint(20, h - 1)
        if px[y * w + x][0] < 140:
            blend_px(px, w, h, x, y, (40, 100, 45, random.randint(30, 90)))
    write_png(os.path.join(ASSET_DIR, "wall.png"), w, h, px)


def make_apple():
    w = h = 64
    px = blank(w, h, (0, 0, 0, 0))
    draw_shadow(px, w, h, 33, 52, 18, 7, alpha=100)
    # apple body
    def apple_color(dx, dy, d):
        # base red with shading
        nx = dx * 0.7 + dy * -0.4
        shade = clamp(140 - nx * 55 - d * 35)
        r = clamp(190 + shade * 0.25 - d * 30)
        g = clamp(45 + shade * 0.10)
        b = clamp(40 + shade * 0.10)
        # highlight
        hl = max(0, 1 - math.sqrt((dx + 0.35) ** 2 + (dy + 0.35) ** 2) * 1.6)
        r = clamp(r + hl * 90)
        g = clamp(g + hl * 70)
        b = clamp(b + hl * 70)
        # subtle yellow streaks
        streak = max(0, math.sin((dx + dy) * 8)) * (1 - d) * 10
        r = clamp(r + streak)
        g = clamp(g + streak * 0.8)
        a = 255
        return (r, g, b, a)

    fill_circle(px, w, h, 28, 34, 16, apple_color)
    fill_circle(px, w, h, 38, 35, 15, apple_color)
    # top dimple
    fill_ellipse(px, w, h, 33, 22, 8, 4, lambda dx, dy, d: (90, 25, 20, clamp(120 * (1 - d))))
    # stem
    for i in range(10):
        t = i / 9
        x = int(33 + t * 3)
        y = int(22 - t * 12)
        for yy in range(y - 1, y + 2):
            for xx in range(x - 1, x + 2):
                if abs(xx - x) + abs(yy - y) <= 2:
                    blend_px(px, w, h, xx, yy, (92, 58, 28, 255))
    # leaf
    for y in range(8, 24):
        for x in range(34, 52):
            dx = (x - 42) / 8.0
            dy = (y - 16) / 6.0
            if abs(dx) + abs(dy) * 0.9 <= 1.0:
                g = clamp(130 - dy * 25 - abs(dx) * 30)
                r = clamp(40 + (1 - abs(dx)) * 20)
                blend_px(px, w, h, x, y, (r, g, 35, 255))
    # leaf vein
    for i in range(14):
        t = i / 13
        x = int(36 + t * 14)
        y = int(20 - t * 6)
        blend_px(px, w, h, x, y, (180, 220, 120, 180))
    write_png(os.path.join(ASSET_DIR, "apple.png"), w, h, px)


def make_snake_head():
    w = h = 64
    px = blank(w, h, (0, 0, 0, 0))
    draw_shadow(px, w, h, 33, 50, 18, 8, alpha=95)

    def skin(dx, dy, d):
        # green snake skin with scales
        angle = math.atan2(dy, dx)
        rings = (math.sin(d * 18) * 0.5 + 0.5)
        scale = (math.sin(angle * 10 + d * 6) * 0.5 + 0.5)
        base_g = 120 + rings * 25 + scale * 10
        base_r = 35 + scale * 10
        base_b = 45 + (1 - scale) * 10
        # lighting
        light = max(0, 1 - math.sqrt((dx + 0.3) ** 2 + (dy + 0.25) ** 2) * 1.2)
        dark = d * 55
        r = clamp(base_r + light * 35 - dark * 0.3)
        g = clamp(base_g + light * 45 - dark)
        b = clamp(base_b + light * 20 - dark * 0.4)
        return (r, g, b, 255)

    fill_ellipse(px, w, h, 32, 34, 20, 17, skin)
    # snout
    fill_ellipse(px, w, h, 44, 35, 10, 10, skin)
    # nostrils
    blend_px(px, w, h, 50, 31, (30, 40, 25, 220))
    blend_px(px, w, h, 50, 38, (30, 40, 25, 220))
    # eyes
    for ex, ey in [(38, 26), (38, 42)]:
        fill_circle(px, w, h, ex, ey, 4.5, lambda dx, dy, d: (230, 235, 210, 255) if d < 1 else None)
        fill_circle(px, w, h, ex + 1.2, ey, 2.6, lambda dx, dy, d: (20, 20, 15, 255) if d < 1 else None)
        fill_circle(px, w, h, ex + 2.0, ey - 1.0, 1.0, lambda dx, dy, d: (255, 255, 255, 220) if d < 1 else None)
    # mouth line
    for x in range(40, 55):
        y = 35 + int(math.sin((x - 40) * 0.3) * 1.2)
        blend_px(px, w, h, x, y, (35, 25, 20, 200))
    # tongue
    for i in range(10):
        t = i / 9
        x = int(54 + t * 8)
        y = int(35 + math.sin(t * 2) * 0.8)
        blend_px(px, w, h, x, y, (200, 60, 60, 255))
        if i > 7:
            blend_px(px, w, h, x + 1, y - 1, (200, 60, 60, 255))
            blend_px(px, w, h, x + 1, y + 1, (200, 60, 60, 255))
    write_png(os.path.join(ASSET_DIR, "snake_head.png"), w, h, px)


def make_snake_body():
    w = h = 64
    px = blank(w, h, (0, 0, 0, 0))
    draw_shadow(px, w, h, 32, 50, 18, 8, alpha=90)

    def skin(dx, dy, d):
        angle = math.atan2(dy, dx)
        rings = (math.sin(d * 16 + 0.8) * 0.5 + 0.5)
        scale = (math.sin(angle * 12 + dy * 2) * 0.5 + 0.5)
        base_g = 115 + rings * 28 + scale * 8
        base_r = 38 + scale * 8
        base_b = 48 + (1 - scale) * 8
        light = max(0, 1 - math.sqrt((dx + 0.25) ** 2 + (dy + 0.3) ** 2) * 1.25)
        dark = d * 55
        r = clamp(base_r + light * 30 - dark * 0.3)
        g = clamp(base_g + light * 40 - dark)
        b = clamp(base_b + light * 18 - dark * 0.4)
        # belly tint
        if dx > 0.15:
            r = clamp(r + 18 * dx)
            g = clamp(g + 22 * dx)
            b = clamp(b + 10 * dx)
        return (r, g, b, 255)

    fill_ellipse(px, w, h, 32, 34, 20, 17, skin)
    # dorsal pattern
    for y in range(18, 50):
        for x in range(12, 52):
            dx = (x - 32) / 20.0
            dy = (y - 34) / 17.0
            d = math.sqrt(dx * dx + dy * dy)
            if d < 0.95:
                if int((y / 4 + x / 10)) % 3 == 0 and dx < -0.1:
                    blend_px(px, w, h, x, y, (25, 55, 25, 50))
    write_png(os.path.join(ASSET_DIR, "snake_body.png"), w, h, px)


def make_snake_turn():
    # reuse body but with a slightly different pattern/shape
    w = h = 64
    px = blank(w, h, (0, 0, 0, 0))
    draw_shadow(px, w, h, 33, 50, 17, 8, alpha=90)

    def skin(dx, dy, d):
        angle = math.atan2(dy, dx)
        scale = (math.sin(angle * 9 + d * 8) * 0.5 + 0.5)
        base_g = 118 + scale * 20
        base_r = 40 + scale * 8
        base_b = 46
        light = max(0, 1 - math.sqrt((dx + 0.2) ** 2 + (dy + 0.3) ** 2) * 1.2)
        dark = d * 50
        r = clamp(base_r + light * 28 - dark * 0.3)
        g = clamp(base_g + light * 38 - dark)
        b = clamp(base_b + light * 16 - dark * 0.4)
        return (r, g, b, 255)

    fill_circle(px, w, h, 32, 34, 18, skin)
    # curve highlight to suggest bend
    for y in range(20, 48):
        for x in range(18, 46):
            dx = (x - 28) / 14
            dy = (y - 30) / 14
            if dx * dx + dy * dy < 1:
                blend_px(px, w, h, x, y, (170, 210, 120, 18))
    write_png(os.path.join(ASSET_DIR, "snake_turn.png"), w, h, px)


def make_snake_tail():
    w = h = 64
    px = blank(w, h, (0, 0, 0, 0))
    draw_shadow(px, w, h, 30, 50, 16, 7, alpha=85)

    def skin(dx, dy, d):
        angle = math.atan2(dy, dx)
        scale = (math.sin(angle * 10 + d * 5) * 0.5 + 0.5)
        base_g = 112 + scale * 22
        base_r = 40 + scale * 8
        base_b = 45
        light = max(0, 1 - math.sqrt((dx + 0.25) ** 2 + (dy + 0.25) ** 2) * 1.3)
        dark = d * 60
        r = clamp(base_r + light * 28 - dark * 0.3)
        g = clamp(base_g + light * 35 - dark)
        b = clamp(base_b + light * 15 - dark * 0.4)
        return (r, g, b, 255)

    # tapered tail: draw multiple ellipses
    for i in range(18):
        t = i / 17
        cx = 40 - t * 18
        cy = 34 + t * 2
        rx = 16 * (1 - t * 0.75)
        ry = 14 * (1 - t * 0.75)
        fill_ellipse(px, w, h, cx, cy, rx, ry, skin)
    # tip
    fill_circle(px, w, h, 18, 37, 3.5, lambda dx, dy, d: (90, 120, 55, 255))
    write_png(os.path.join(ASSET_DIR, "snake_tail.png"), w, h, px)


def main():
    make_ground()
    make_wall()
    make_apple()
    make_snake_head()
    make_snake_body()
    make_snake_turn()
    make_snake_tail()
    print("generated", len(os.listdir(ASSET_DIR)), "assets")


if __name__ == "__main__":
    main()
