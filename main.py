#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

Stdlib-only program. Draws one editorial image (1024x1024 PNG) of a golden
retriever sitting next to a sofa cushion it has very obviously exploded,
wearing its most innocent face, with a speech bubble: "It wasn't me."
Writes /output/entry.png. No Pillow: hand-rolled PNG encoder + 2x
supersampled software rasteriser.
"""
import math
import os
import struct
import zlib

W, H = 1024, 1024
SS = 2
BW, BH = W * SS, H * SS
buf = bytearray(BW * BH * 3)


def rgb(h):
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


CREAM = rgb("F3E6CF")
WOOD = rgb("B98A5A")
WOOD2 = rgb("A87A4E")
RUG = rgb("C96F4A")
RUG2 = rgb("B85C3C")
TEAL = rgb("3E7C7B")
TEAL2 = rgb("4A8F8D")
TEAL3 = rgb("356B6A")
FLUFF = rgb("FFF8EE")
GOLD = rgb("D9A441")
GOLD2 = rgb("C68F2E")
EAR = rgb("A96F1F")
DARK = rgb("2B2118")
WHITE = rgb("FFFFFF")
BUB = rgb("FFFDF6")
INK = rgb("33302B")


def _row(y, x0, x1, c):
    if y < 0 or y >= BH:
        return
    x0 = max(0, x0)
    x1 = min(BW, x1)
    if x1 <= x0:
        return
    i = (y * BW + x0) * 3
    buf[i:i + (x1 - x0) * 3] = bytes(c) * (x1 - x0)


def fill_rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = x0 * SS, y0 * SS, x1 * SS, y1 * SS
    for y in range(max(0, y0), min(BH, y1)):
        _row(y, x0, x1, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(max(0, cy - ry), min(BH, cy + ry + 1)):
        dy = (y - cy) / ry
        if abs(dy) > 1:
            continue
        dx = int(rx * math.sqrt(1 - dy * dy))
        _row(y, cx - dx, cx + dx + 1, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def rrect(x0, y0, x1, y1, r, c):
    fill_rect(x0 + r, y0, x1 - r, y1, c)
    fill_rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def thick_line(x0, y0, x1, y1, w, c):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        t = i / n
        circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), w // 2, c)


def cloud(cx, cy, r, c):
    for dx, dy, rr in ((0, 0, r), (-r, r // 3, r * 3 // 4),
                       (r, r // 3, r * 3 // 4), (-r // 2, -r // 2, r * 2 // 3),
                       (r // 2, -r // 2, r * 2 // 3), (0, r // 2, r * 3 // 4)):
        circle(cx + dx, cy + dy, rr, c)


# --- 5x7 bitmap font (chars needed for "It wasn't me.") ---
FONT = {
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "t": ("00100", "00100", "01110", "00100", "00100", "00100", "00110"),
    "w": ("00000", "00000", "10001", "10001", "10101", "10101", "01010"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(x, y, s, scale, c):
    cx = x
    for ch in s:
        g = FONT[ch]
        for row in range(7):
            for col in range(5):
                if g[row][col] == "1":
                    fill_rect(cx + col * scale, y + row * scale,
                              cx + (col + 1) * scale, y + (row + 1) * scale, c)
        cx += 6 * scale


# --- scene: living room ---
fill_rect(0, 0, W, 660, CREAM)          # wall
fill_rect(0, 660, W, H, WOOD)           # floor
fill_rect(0, 648, W, 664, WOOD2)        # baseboard
for px in range(0, W, 128):             # floor planks
    fill_rect(px, 664, px + 3, H, WOOD2)
# framed picture on the wall
rrect(120, 120, 320, 280, 12, WHITE)
fill_rect(140, 140, 300, 260, TEAL2)
ellipse(220, 205, 42, 52, GOLD)
circle(205, 190, 7, DARK)
circle(235, 190, 7, DARK)
# rug
ellipse(512, 880, 380, 90, RUG)
ellipse(512, 880, 330, 70, RUG2)

# --- sofa ---
rrect(80, 380, 700, 700, 28, TEAL3)     # back + base
rrect(100, 400, 380, 600, 20, TEAL)     # left back cushion (intact)
rrect(400, 400, 680, 600, 20, TEAL)     # right back cushion
rrect(100, 580, 380, 690, 16, TEAL2)    # left seat cushion (intact)
rrect(80, 520, 130, 700, 16, TEAL)      # left armrest
rrect(650, 520, 700, 700, 16, TEAL)     # right armrest
# exploded right seat cushion: tilted, stuffing everywhere
fill_rect(420, 560, 640, 640, TEAL2)
cloud(470, 540, 34, FLUFF)
cloud(560, 520, 40, FLUFF)
cloud(640, 560, 30, FLUFF)
cloud(430, 610, 26, FLUFF)
cloud(600, 620, 28, FLUFF)
cloud(700, 500, 24, FLUFF)
cloud(380, 500, 20, FLUFF)
# fluff scattered on the floor
cloud(760, 830, 22, FLUFF)
cloud(330, 850, 18, FLUFF)
cloud(880, 880, 20, FLUFF)

# --- golden retriever (sitting, innocent) ---
ellipse(820, 780, 118, 135, GOLD)      # body
ellipse(820, 700, 95, 80, GOLD2)       # chest shadow
ellipse(700, 820, 55, 70, GOLD)        # haunch
thick_line(700, 830, 640, 900, 26, GOLD)  # tail
cloud(632, 905, 18, FLUFF)             # tail tip fluff
ellipse(800, 880, 34, 55, GOLD)        # front leg
ellipse(862, 880, 34, 55, GOLD)        # front leg
circle(800, 930, 30, GOLD2)            # paw
circle(862, 930, 30, GOLD2)            # paw
circle(820, 560, 88, GOLD)             # head
ellipse(738, 560, 26, 62, EAR)         # left ear
ellipse(902, 560, 26, 62, EAR)         # right ear
ellipse(820, 600, 52, 42, GOLD2)       # snout
circle(820, 578, 16, DARK)             # nose
circle(800, 540, 11, DARK)             # left eye
circle(840, 540, 11, DARK)             # right eye
circle(803, 537, 4, WHITE)             # eye sparkle
circle(843, 537, 4, WHITE)
thick_line(820, 596, 820, 612, 5, DARK)  # mouth line
thick_line(820, 612, 800, 622, 5, DARK)
thick_line(820, 612, 840, 622, 5, DARK)
cloud(760, 480, 16, FLUFF)             # fluff stuck on head
cloud(905, 505, 12, FLUFF)             # fluff stuck on right ear
cloud(112, 540, 14, FLUFF)             # fluff on the left armrest
circle(240, 500, 6, TEAL3)             # cushion button, left back
circle(540, 500, 6, TEAL3)             # cushion button, right back

# --- speech bubble ---
rrect(520, 150, 950, 280, 34, BUB)
thick_line(700, 280, 760, 340, 18, BUB)
thick_line(760, 340, 800, 280, 18, BUB)
draw_text(585, 195, "It wasn't me.", 5, INK)


def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                for dx in range(SS):
                    i = ((y * SS + dy) * BW + (x * SS + dx)) * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            raw += bytes((r // 4, g // 4, b // 4))
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


if __name__ == "__main__":
    n = save_png("/output/entry.png")
    print("wrote /output/entry.png", n, "bytes")
