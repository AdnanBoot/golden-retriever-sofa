#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

Stdlib-only editorial cartoon: a golden retriever sits proudly in the
middle of an exploded sofa cushion, white fluff everywhere, wearing the
unshakeable calm of a dog who is certain nothing happened.

    "It wasn't me."

Run:  python3 main.py
Writes: /output/entry.png  (1024x1024, < 1 MiB, hand-rolled PNG encoder)

No Pillow, no external assets: the picture is rasterised by hand at 2x
supersampling and downsampled, then zlib-compressed into a PNG.
"""

import os
import struct
import zlib

W, H = 1024, 1024
SS = 2                      # supersample factor
SW, SH = W * SS, H * SS

# ---------------------------------------------------------------- palette
CREAM   = (246, 232, 200)   # wall
WALL_LO = (238, 214, 170)
FLOOR   = (205, 150, 92)
RUG     = (176, 92, 78)
TEAL    = (62, 124, 123)    # sofa
TEAL_D  = (44, 96, 95)
TEAL_L  = (86, 150, 148)
GOLD    = (232, 169, 76)    # retriever coat
GOLD_D  = (198, 127, 46)
GOLD_L  = (244, 196, 120)
CREAMF  = (250, 238, 205)   # chest / muzzle
FLUFF   = (255, 255, 255)
FLUFF_S = (226, 228, 232)
INK     = (58, 38, 24)      # outlines
NOSE    = (43, 28, 18)
PINK    = (214, 130, 120)
BUBBLE  = (255, 253, 246)

# ------------------------------------------------------------------ canvas
class Canvas:
    def __init__(self):
        self.px = bytearray(SW * SH * 3)
        self.fill_rect(0, 0, W, H, CREAM)

    def _set(self, x, y, c):
        if 0 <= x < SW and 0 <= y < SH:
            i = (y * SW + x) * 3
            self.px[i:i + 3] = bytes(c)

    def fill_rect(self, x0, y0, x1, y1, c):
        x0, y0 = max(0, int(x0 * SS)), max(0, int(y0 * SS))
        x1, y1 = min(SW, int(x1 * SS)), min(SH, int(y1 * SS))
        for y in range(y0, y1):
            base = y * SW * 3
            for x in range(x0, x1):
                i = base + x * 3
                self.px[i:i + 3] = bytes(c)

    def fill_ellipse(self, cx, cy, rx, ry, c):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        x0, x1 = max(0, int(cx - rx)), min(SW - 1, int(cx + rx) + 1)
        y0, y1 = max(0, int(cy - ry)), min(SH - 1, int(cy + ry) + 1)
        for y in range(y0, y1):
            dy = (y + 0.5 - cy) / ry
            t = 1.0 - dy * dy
            if t < 0:
                continue
            dx = rx * (t ** 0.5)
            xa, xb = max(x0, int(cx - dx)), min(x1, int(cx + dx) + 1)
            base = y * SW * 3
            for x in range(xa, xb):
                i = base + x * 3
                self.px[i:i + 3] = bytes(c)

    def fill_poly(self, pts, c):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        y0, y1 = max(0, int(min(ys))), min(SH - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa, xb = max(0, int(xs[k])), min(SW - 1, int(xs[k + 1]) + 1)
                base = y * SW * 3
                for x in range(xa, xb):
                    i = base + x * 3
                    self.px[i:i + 3] = bytes(c)

    def disc(self, cx, cy, r, c):
        self.fill_ellipse(cx, cy, r, r, c)

    def ring(self, cx, cy, r, t, c, inner):
        """Filled ring (outline circle) of thickness t; inner repainted
        with the colour that was underneath."""
        self.disc(cx, cy, r, c)
        self.disc(cx, cy, max(1, r - t), inner)

    def thick_line(self, x0, y0, x1, y1, w, c):
        import math
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        self.fill_poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                        (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)
        self.disc(x0, y0, w / 2, c)
        self.disc(x1, y1, w / 2, c)

    def round_rect(self, x0, y0, x1, y1, r, c):
        self.fill_rect(x0 + r, y0, x1 - r, y1, c)
        self.fill_rect(x0, y0 + r, x1, y1 - r, c)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.disc(cx, cy, r, c)

    def downsample(self):
        out = bytearray(W * H * 3)
        for y in range(H):
            for x in range(W):
                acc = [0, 0, 0]
                for dy in range(SS):
                    base = ((y * SS + dy) * SW + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        acc[0] += self.px[i]
                        acc[1] += self.px[i + 1]
                        acc[2] += self.px[i + 2]
                o = (y * W + x) * 3
                n = SS * SS
                out[o:o + 3] = bytes((a // n for a in acc))
        return bytes(out)


# -------------------------------------------------------------------- scene
# 5x7 bitmap font, only the glyphs the bubble needs.
GLYPHS = {
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "t": ("00100", "00100", "01110", "00100", "00100", "00100", "01110"),
    "w": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "a": ("00000", "01110", "00001", "01111", "10001", "10001", "01111"),
    "s": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "n": ("00000", "00000", "11010", "10101", "10001", "10001", "10001"),
    "'": ("00100", "00100", "00100", "00000", "00000", "00000", "00000"),
    "m": ("00000", "00000", "11011", "10101", "10101", "10001", "10001"),
    "e": ("00000", "01110", "10001", "11111", "10000", "10001", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(cv, text, x, y, scale, c):
    cx = x
    for ch in text:
        g = GLYPHS.get(ch, GLYPHS[" "])
        for row, bits in enumerate(g):
            for col, b in enumerate(bits):
                if b == "1":
                    cv.fill_rect(cx + col * scale, y + row * scale,
                                 cx + (col + 1) * scale,
                                 y + (row + 1) * scale, c)
        cx += 6 * scale
    return cx - x


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def fluff_puff(cv, cx, cy, s):
    """One cloud-like white fluff puff made of overlapping discs."""
    for dx, dy, r in ((-0.9, 0.1, 0.55), (0.9, 0.15, 0.55), (0, -0.45, 0.6),
                      (-0.45, 0.45, 0.5), (0.45, 0.45, 0.5), (0, 0.1, 0.75)):
        cv.disc(cx + dx * s, cy + dy * s, r * s, FLUFF)
    cv.ring(cx, cy, int(0.85 * s), 5, FLUFF_S, FLUFF)


def draw_room(cv):
    cv.fill_rect(0, 0, W, 690, CREAM)
    cv.fill_rect(0, 690, W, H, FLOOR)
    # skirting board + wall shading
    cv.fill_rect(0, 668, W, 692, WALL_LO)
    # rug
    cv.round_rect(120, 880, 904, 1000, 40, RUG)
    cv.round_rect(150, 900, 874, 980, 28, (196, 110, 92))
    # framed picture on the wall (a tiny landscape, slightly crooked)
    cv.fill_rect(96, 96, 246, 206, INK)
    cv.fill_rect(104, 104, 238, 198, (168, 208, 222))
    cv.fill_ellipse(150, 150, 26, 26, (250, 214, 120))
    cv.fill_poly([(104, 198), (160, 140), (210, 198)], (96, 140, 96))
    cv.fill_poly([(170, 198), (215, 150), (238, 198)], (70, 116, 78))
    # window, right side, below the speech bubble
    cv.fill_rect(820, 300, 950, 480, INK)
    cv.fill_rect(828, 308, 942, 472, (178, 216, 232))
    cv.thick_line(885, 308, 885, 472, 8, INK)
    cv.thick_line(828, 390, 942, 390, 8, INK)
    cv.fill_ellipse(852, 338, 18, 18, (250, 222, 130))


def draw_sofa(cv):
    # back + arms, teal; seat is where the cushion used to be
    cv.round_rect(84, 520, 940, 930, 46, TEAL)
    cv.round_rect(84, 520, 940, 620, 46, TEAL_L)
    cv.fill_rect(84, 580, 940, 620, TEAL_L)
    # back cushions
    cv.round_rect(150, 560, 420, 700, 30, TEAL_D)
    cv.round_rect(604, 560, 874, 700, 30, TEAL_D)
    # armrests
    cv.round_rect(84, 620, 190, 930, 40, TEAL_D)
    cv.round_rect(834, 620, 940, 930, 40, TEAL_D)
    # wooden legs
    cv.fill_rect(150, 930, 190, 968, INK)
    cv.fill_rect(834, 930, 874, 968, INK)


def draw_cushion(cv):
    """The exploded cushion: a torn seat cushion, seam burst open,
    fluff erupting out of the tear and drifting everywhere."""
    # cushion body, tilted, torn open along the top seam - wide enough
    # to show on both sides of the dog sitting on it
    cv.fill_poly([(240, 700), (780, 690), (820, 830), (200, 850)], (232, 214, 170))
    # cushion piping
    cv.thick_line(240, 700, 780, 690, 8, (196, 172, 122))
    cv.thick_line(780, 690, 820, 830, 8, (196, 172, 122))
    cv.thick_line(820, 830, 200, 850, 8, (196, 172, 122))
    cv.thick_line(200, 850, 240, 700, 8, (196, 172, 122))
    # the burst seam: jagged tear across the cushion
    tear = [(270, 742), (312, 718), (348, 748), (392, 716), (432, 744),
            (474, 714), (516, 746), (558, 718), (600, 742), (640, 724),
            (682, 746), (724, 720), (766, 742)]
    for (x0, y0), (x1, y1) in zip(tear, tear[1:]):
        cv.thick_line(x0, y0, x1, y1, 10, INK)
    # fluff erupting from the tear, bursting out around the dog
    for cx, cy, s in ((380, 700, 34), (470, 690, 42), (560, 696, 38),
                      (640, 706, 30), (420, 660, 26), (520, 656, 30),
                      (610, 664, 24), (330, 716, 22), (690, 716, 22),
                      (296, 700, 30), (724, 700, 30), (268, 648, 24),
                      (752, 648, 24), (398, 636, 22), (622, 636, 22)):
        fluff_puff(cv, cx, cy, s)
    # fluff scattered on the sofa and floor
    for cx, cy, s in ((210, 760, 26), (800, 780, 30), (150, 880, 24),
                      (880, 900, 26), (260, 950, 22), (760, 950, 22),
                      (120, 640, 20), (900, 660, 20), (940, 800, 18)):
        fluff_puff(cv, cx, cy, s)
    # fluff drifting in the air
    for cx, cy, s in ((180, 420, 20), (300, 300, 24), (830, 380, 22),
                      (720, 260, 18), (120, 500, 16), (920, 480, 16),
                      (420, 220, 18), (640, 180, 16)):
        fluff_puff(cv, cx, cy, s)


def draw_dog(cv):
    cx = 512
    # shadow under the dog
    cv.fill_ellipse(cx, 872, 190, 34, (0, 0, 0))
    # tail, curled out to the right, wagging into the fluff
    cv.fill_ellipse(690, 800, 78, 30, GOLD)
    cv.fill_ellipse(690, 800, 62, 20, GOLD_L)
    cv.fill_ellipse(742, 782, 34, 22, FLUFF)
    # haunches / sitting body
    cv.fill_ellipse(cx, 760, 175, 150, GOLD)
    cv.fill_ellipse(cx, 790, 120, 95, CREAMF)          # chest
    # back legs tucked at the sides
    cv.fill_ellipse(cx - 150, 830, 62, 46, GOLD_D)
    cv.fill_ellipse(cx + 150, 830, 62, 46, GOLD_D)
    # front legs, straight down, paws on the cushion
    cv.fill_rect(cx - 96, 760, cx - 36, 884, GOLD)
    cv.fill_rect(cx + 36, 760, cx + 96, 884, GOLD)
    cv.disc(cx - 66, 884, 34, GOLD)
    cv.disc(cx + 66, 884, 34, GOLD)
    cv.disc(cx - 66, 884, 26, CREAMF)
    cv.disc(cx + 66, 884, 26, CREAMF)
    # neck ruff
    cv.fill_ellipse(cx, 640, 96, 52, GOLD_L)
    # ears, long and floppy
    cv.fill_ellipse(cx - 138, 520, 46, 96, GOLD_D)
    cv.fill_ellipse(cx + 138, 520, 46, 96, GOLD_D)
    cv.fill_ellipse(cx - 138, 528, 28, 74, (178, 108, 38))
    cv.fill_ellipse(cx + 138, 528, 28, 74, (178, 108, 38))
    # head
    cv.disc(cx, 470, 138, GOLD)
    cv.disc(cx, 470, 138, GOLD)
    # forehead fluff + a guilty tuft of cushion fluff stuck on his head
    cv.fill_ellipse(cx, 372, 70, 34, GOLD_L)
    fluff_puff(cv, cx - 46, 348, 26)
    fluff_puff(cv, cx + 30, 336, 20)
    # muzzle
    cv.fill_ellipse(cx, 540, 88, 62, CREAMF)
    # nose
    cv.fill_ellipse(cx, 512, 34, 24, NOSE)
    cv.disc(cx - 12, 504, 6, (120, 90, 70))
    # mouth: small smug closed smile
    cv.thick_line(cx - 40, 556, cx, 566, 7, INK)
    cv.thick_line(cx, 566, cx + 40, 556, 7, INK)
    cv.thick_line(cx, 536, cx, 566, 6, INK)
    # eyes: half-lidded, smug and unbothered (looking slightly aside)
    for ex in (cx - 62, cx + 62):
        cv.disc(ex, 452, 24, (255, 255, 255))
        cv.disc(ex + 4, 456, 13, NOSE)
        cv.disc(ex + 8, 452, 4, (255, 255, 255))
        # heavy upper lid = the "who, me?" look
        cv.fill_ellipse(ex, 436, 26, 16, GOLD)
        cv.thick_line(ex - 26, 436, ex + 26, 436, 6, INK)
    # eyebrows raised in innocent surprise
    cv.thick_line(cx - 92, 408, cx - 40, 396, 7, INK)
    cv.thick_line(cx + 40, 396, cx + 92, 408, 7, INK)
    # fluff stuck to his cheek and chest (the evidence)
    fluff_puff(cv, cx - 118, 560, 20)
    fluff_puff(cv, cx + 112, 700, 18)
    fluff_puff(cv, cx - 30, 700, 16)


def draw_bubble(cv):
    x0, y0, x1, y1 = 560, 44, 972, 196
    cv.round_rect(x0, y0, x1, y1, 30, BUBBLE)
    cv.round_rect(x0 + 5, y0 + 5, x1 - 5, y1 - 5, 26, BUBBLE)
    # outline
    cv.thick_line(x0 + 30, y0, x1 - 30, y0, 7, INK)
    cv.thick_line(x0 + 30, y1, x1 - 30, y1, 7, INK)
    cv.thick_line(x0, y0 + 30, x0, y1 - 30, 7, INK)
    cv.thick_line(x1, y0 + 30, x1, y1 - 30, 7, INK)
    # tail pointing down-left at the dog
    cv.fill_poly([(640, 190), (700, 190), (612, 268)], BUBBLE)
    cv.thick_line(640, 190, 612, 268, 7, INK)
    cv.thick_line(700, 190, 612, 268, 7, INK)
    text = "It wasn't me."
    tw = text_width(text, 6)
    draw_text(cv, text, x0 + (x1 - x0 - tw) // 2, y0 + 52, 6, INK)


# --------------------------------------------------------------------- png
def _chunk(kind, data):
    c = struct.pack(">I", len(data)) + kind + data
    return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_png(path, rgb, w, h):
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    cv = Canvas()
    draw_room(cv)
    draw_sofa(cv)
    draw_cushion(cv)
    draw_dog(cv)
    draw_bubble(cv)
    rgb = cv.downsample()
    os.makedirs("/output", exist_ok=True)
    n = write_png("/output/entry.png", rgb, W, H)
    print("wrote /output/entry.png", n, "bytes")


if __name__ == "__main__":
    main()
