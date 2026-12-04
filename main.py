#!/usr/bin/env python3
"""The Daily Orbit - 4 December 2026.

Draws one newspaper-front-page-style image (1024x1024 PNG) summing up
Friday 4 December 2026's world news, using only the Python standard library.
The picture is rendered fresh on every run from the code below: no image
files are read, no network access, no timestamps, so two runs write
identical bytes.

Run:  python3 main.py            (writes $MAKEFUN_OUTPUT_DIR/entry.png,
                                  default /output/entry.png)
      python3 main.py --local    (writes assets/entry.png next to main.py)
"""

import os
import struct
import sys
import zlib

WIDTH = 1024
HEIGHT = 1024
MAX_BYTES = 1048576

# ---------------------------------------------------------------------------
# 5x7 bitmap font (drawn for this entry; uppercase letters, digits and
# common punctuation). Each glyph is 7 rows of 5 bits, '#' = ink.
# ---------------------------------------------------------------------------

_FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    '*': ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
}


def text_width(text, scale):
    """Pixel width of text rendered at the given scale (6 px per char)."""
    return len(text) * 6 * scale - scale


# ---------------------------------------------------------------------------
# Canvas: an RGB image held as a bytearray, with small drawing primitives.
# ---------------------------------------------------------------------------

PAPER = (247, 242, 231)
INK = (18, 18, 18)
RED = (178, 34, 34)
BLUE = (28, 78, 138)
GREY = (112, 106, 96)
LIGHT = (232, 226, 212)


class Canvas:
    def __init__(self, width, height, bg=PAPER):
        self.w = width
        self.h = height
        buf = bytearray(width * height * 3)
        for i in range(width * height):
            buf[3 * i] = bg[0]
            buf[3 * i + 1] = bg[1]
            buf[3 * i + 2] = bg[2]
        self.px = buf

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def rect(self, x, y, w, h, color):
        for yy in range(max(0, y), min(self.h, y + h)):
            base = (yy * self.w + max(0, x)) * 3
            for xx in range(max(0, x), min(self.w, x + w)):
                i = base + (xx - max(0, x)) * 3
                self.px[i] = color[0]
                self.px[i + 1] = color[1]
                self.px[i + 2] = color[2]

    def hline(self, x0, x1, y, color, thick=1):
        self.rect(min(x0, x1), y, abs(x1 - x0) + 1, thick, color)

    def vline(self, x, y0, y1, color, thick=1):
        self.rect(x, min(y0, y1), thick, abs(y1 - y0) + 1, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        """Bresenham line with a square brush of side `thick`."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.rect(x - thick // 2, y - thick // 2, thick, thick, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, color, thick=2):
        import math
        steps = max(24, int(2 * math.pi * r))
        for i in range(steps):
            a = 2 * math.pi * i / steps
            self.rect(int(cx + r * math.cos(a)) - thick // 2,
                      int(cy + r * math.sin(a)) - thick // 2,
                      thick, thick, color)

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            half = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
            self.hline(cx - half, cx + half, yy, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        """Filled triangle by scanline interpolation."""
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        for y in range(ay, cy + 1):
            if y < by:
                xa = ax + (bx - ax) * (y - ay) / max(1, by - ay)
                xb = ax + (cx - ax) * (y - ay) / max(1, cy - ay)
            else:
                xa = bx + (cx - bx) * (y - by) / max(1, cy - by)
                xb = ax + (cx - ax) * (y - ay) / max(1, cy - ay)
            self.hline(int(min(xa, xb)), int(max(xa, xb)), y, color)

    def text(self, x, y, s, scale, color):
        """Draw uppercase text; unknown chars render as blanks."""
        cx = x
        for ch in s.upper():
            glyph = _FONT.get(ch)
            if glyph:
                for row, bits in enumerate(glyph):
                    for col, bit in enumerate(bits):
                        if bit == '1':
                            self.rect(cx + col * scale, y + row * scale,
                                      scale, scale, color)
            cx += 6 * scale
        return cx

    def text_centred(self, cx, y, s, scale, color):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, color)

    def wrap(self, x, y, s, scale, max_width, color, leading=None):
        """Word-wrap text into lines no wider than max_width. Returns end y."""
        words = s.upper().split()
        lines = []
        cur = ""
        for w in words:
            trial = (cur + " " + w).strip()
            if text_width(trial, scale) <= max_width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        step = leading if leading is not None else 7 * scale + 4
        for line in lines:
            self.text(x, y, line, scale, color)
            y += step
        return y


# ---------------------------------------------------------------------------
# Minimal PNG encoder (no interlace, filter 0 on every row).
# ---------------------------------------------------------------------------

def encode_png(canvas):
    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def png_size(data):
    """(width, height) read from a PNG's IHDR, or None if not a PNG."""
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    if data[12:16] != b"IHDR":
        return None
    w, h = struct.unpack(">II", data[16:24])
    return w, h


# ---------------------------------------------------------------------------
# Small line-art icons, drawn with the canvas primitives.
# ---------------------------------------------------------------------------

def icon_chip(c, x, y, s):
    """A microchip: square body, inner die, pins on all four sides."""
    c.rect(x, y, s, s, INK)
    c.rect(x + 3, y + 3, s - 6, s - 6, PAPER)
    c.rect(x + s // 3, y + s // 3, s // 3, s // 3, RED)
    for i in range(3):
        off = s // 4 + i * s // 4
        c.rect(x + off - 1, y - 8, 3, 8, INK)
        c.rect(x + off - 1, y + s, 3, 8, INK)
        c.rect(x - 8, y + off - 1, 8, 3, INK)
        c.rect(x + s, y + off - 1, 8, 3, INK)


def icon_bike(c, x, y, s):
    """A bicycle: two wheels, frame, handlebar, saddle."""
    r = s // 4
    cx0, cy = x + r, y + 3 * s // 5
    cx1 = x + s - r
    c.circle(cx0, cy, r, INK, 3)
    c.circle(cx1, cy, r, INK, 3)
    c.line(cx0, cy, x + s // 2, y + s // 5, INK, 3)
    c.line(x + s // 2, y + s // 5, cx1, cy, INK, 3)
    c.line(cx0, cy, cx1, cy, INK, 3)
    c.line(x + s // 2, y + s // 5, x + s // 2 + s // 8, cy, INK, 3)
    c.line(x + s // 2 + s // 8, cy, cx1, cy, INK, 3)
    c.line(x + s // 2, y + s // 5, x + s // 2 - s // 10, y + s // 10, INK, 3)
    c.line(x + s // 2 - s // 10, y + s // 10, x + s // 2 - s // 5,
           y + s // 10, INK, 3)
    c.line(cx1, cy, cx1 + s // 12, y + s // 6, INK, 3)
    c.line(cx1 + s // 12, y + s // 6, cx1 + s // 5, y + s // 6, INK, 3)


def icon_ballot(c, x, y, s):
    """A ballot box: paper slip dropping through the slot, red tick inside."""
    # Paper slip rising out of the slot (filled paper + drawn border).
    sx, sy, sw, sh = x + s // 3, y, s // 3, s // 3 + 6
    c.rect(sx, sy, sw, sh, PAPER)
    c.hline(sx, sx + sw - 1, sy, INK, 2)
    c.hline(sx, sx + sw - 1, sy + sh - 1, INK, 2)
    c.vline(sx, sy, sy + sh - 1, INK, 2)
    c.vline(sx + sw - 1, sy, sy + sh - 1, INK, 2)
    c.hline(sx + 5, sx + sw - 5, sy + s // 6, INK, 2)
    c.hline(sx + 5, sx + sw - 5, sy + s // 4, INK, 2)
    # Box body with a slot across the top.
    c.rect(x, y + s // 3, s, 2 * s // 3, INK)
    c.rect(x + 3, y + s // 3 + 3, s - 6, 2 * s // 3 - 6, PAPER)
    c.rect(x + s // 4, y + s // 3 + 6, s // 2, 4, INK)
    # Red tick inside the box.
    c.line(x + s // 4, y + s - s // 5, x + s // 2 - 2, y + s - s // 12, RED, 4)
    c.line(x + s // 2 - 2, y + s - s // 12, x + 3 * s // 4, y + s // 2, RED, 4)


def icon_tree(c, x, y, s):
    """A Christmas tree: three tiers, trunk, star, baubles."""
    c.triangle(x + s // 2, y, x + s // 5, y + s // 3,
               x + 4 * s // 5, y + s // 3, (34, 120, 60))
    c.triangle(x + s // 2, y + s // 5, x + s // 10, y + 3 * s // 5,
               x + 9 * s // 10, y + 3 * s // 5, (34, 120, 60))
    c.triangle(x + s // 2, y + 2 * s // 5, x, y + 5 * s // 6,
               x + s, y + 5 * s // 6, (34, 120, 60))
    c.rect(x + 9 * s // 20, y + 5 * s // 6, s // 10, s // 6, (120, 72, 20))
    cx, cy = x + s // 2, y - 6
    c.line(cx - 8, cy, cx + 8, cy, (212, 175, 55), 3)
    c.line(cx, cy - 8, cx, cy + 8, (212, 175, 55), 3)
    for bx, by in ((x + s // 3, y + s // 2), (x + 2 * s // 3, y + s // 2),
                   (x + s // 2, y + 2 * s // 3), (x + s // 4, y + 3 * s // 4),
                   (x + 3 * s // 4, y + 3 * s // 4)):
        c.disc(bx, by, 5, RED)


def draw_lead_art(c, x, y, w, h):
    """Lead illustration: a globe over a rising temperature arrow, with a
    thermometer at the side - the warming world behind Canada's climate U-turn."""
    cx, cy, r = x + w // 3, y + h // 2 + 6, min(w, h) // 2 - 18
    # Sun rays behind the globe.
    import math
    for i in range(12):
        a = 2 * math.pi * i / 12
        c.line(int(cx + (r + 8) * math.cos(a)), int(cy + (r + 8) * math.sin(a)),
               int(cx + (r + 20) * math.cos(a)), int(cy + (r + 20) * math.sin(a)),
               (212, 175, 55), 3)
    c.disc(cx, cy, r, (186, 220, 235))
    c.circle(cx, cy, r, INK, 3)
    # Latitude lines.
    for dy, half in ((-r // 2, None), (0, None), (r // 2, None)):
        hw = int((r * r - dy * dy) ** 0.5)
        c.hline(cx - hw, cx + hw, cy + dy, BLUE, 2)
    # Longitude ellipse (approximated with two arcs of points).
    for i in range(60):
        a = math.pi * i / 60
        px = int(cx + r * 0.45 * math.cos(a))
        py = int(cy + r * math.sin(a))
        c.set(px, py, BLUE)
        c.set(px + 1, py, BLUE)
    # Continents as simple land blobs.
    for bx, by, br in ((cx - r // 3, cy - r // 3, r // 4),
                       (cx + r // 4, cy - r // 6, r // 5),
                       (cx - r // 6, cy + r // 3, r // 4),
                       (cx + r // 3, cy + r // 4, r // 6)):
        c.disc(bx, by, br, (46, 125, 70))
    # Rising arrow across the globe.
    c.line(cx - r + 6, cy + r - 14, cx + r - 10, cy - r + 16, RED, 5)
    c.line(cx + r - 10, cy - r + 16, cx + r - 34, cy - r + 18, RED, 5)
    c.line(cx + r - 10, cy - r + 16, cx + r - 12, cy - r + 40, RED, 5)
    # Thermometer at the right.
    tx = x + w - 52
    c.rect(tx, y + 26, 22, h - 78, PAPER)
    c.rect(tx, y + 26, 22, h - 78, INK)
    c.rect(tx + 3, y + 29, 16, h - 84, PAPER)
    c.rect(tx + 3, y + h // 2, 16, h // 2 - 52, RED)
    c.disc(tx + 11, y + h - 44, 20, RED)
    c.circle(tx + 11, y + h - 44, 20, INK, 3)
    c.disc(tx + 11, y + h - 44, 12, (240, 120, 120))
    for i in range(4):
        ty = y + 40 + i * (h - 110) // 3
        c.hline(tx + 22, tx + 34, ty, INK, 2)


# ---------------------------------------------------------------------------
# The front page.
# ---------------------------------------------------------------------------

MARGIN = 36
RIGHT = WIDTH - MARGIN


def draw_front_page():
    c = Canvas(WIDTH, HEIGHT)

    # Masthead.
    c.text_centred(WIDTH // 2, 30, "THE DAILY ORBIT", 7, INK)
    c.hline(MARGIN, RIGHT, 96, INK, 2)
    c.text(MARGIN, 106, "FRIDAY, 4 DECEMBER 2026", 2, INK)
    right_tag = "FIVE STORIES - ONE PAGE"
    c.text(RIGHT - text_width(right_tag, 2), 106, right_tag, 2, RED)
    c.hline(MARGIN, RIGHT, 128, INK, 5)
    c.hline(MARGIN, RIGHT, 136, INK, 2)

    # ---- Lead story: Canada's climate U-turn. ----
    y = 154
    c.text(MARGIN, y, "CLIMATE - CANADA", 2, RED)
    y += 30
    c.text(MARGIN, y, "CANADA DROPS ITS", 4, INK)
    y += 34
    c.text(MARGIN, y, "2030 CLIMATE TARGET", 4, INK)
    y += 40
    y = c.wrap(MARGIN, y,
               "Prime Minister Mark Carney admitted Canada will miss the "
               "2030 goal and passed Bill C-39 to fast-track major projects.",
               2, 590, INK)
    y += 6
    y = c.wrap(MARGIN, y,
               "Ottawa - Carney told Canadians the old target was "
               "\"well-intentioned\" but no longer fits. Emissions are on "
               "track to fall only about 25% below 2005 levels, not the "
               "40-45% pledged. His new plan bets on clean-energy "
               "investment, not bans - and on building pipelines and "
               "power lines faster. The House passed Bill C-39, 169-153.",
               2, 590, GREY)
    draw_lead_art(c, 660, 150, RIGHT - 660, 268)
    c.text_centred(824, 424, "THE WORLD WARMS AS OTTAWA PIVOTS", 1, GREY)

    # ---- Divider, then four stories in a 2x2 grid. ----
    c.hline(MARGIN, RIGHT, 448, INK, 3)
    stories = [
        ("TECH - WASHINGTON", "WARREN: REFER HUANG TO JUSTICE DEPT",
         "Senator Elizabeth Warren said Nvidia chief Jensen Huang "
         "\"demonstrably lied to Congress\" about AI chips reaching China "
         "and will seek a Justice Department referral.",
         icon_chip),
        ("CITIES - NEW YORK", "NEW YORK BANS FAST E-BIKES",
         "The City Council voted to ban Class 3 e-bikes, capable of "
         "25 mph, after 19 deaths this year. Sales go first; street use "
         "is phased out over three years.",
         icon_bike),
        ("POLITICS - ISRAEL", "EISENKOT NEARS NEW GOVERNMENT",
         "Six MPs from Naftali Bennett's own party defied him and joined "
         "talks with Gadi Eisenkot, putting a change government within "
         "reach before Sunday's deadline.",
         icon_ballot),
        ("HOLIDAYS - WASHINGTON", "TRUMP LIGHTS NATIONAL TREE",
         "President Trump and the First Lady lit the 104th National "
         "Christmas Tree on the Ellipse - a 35-foot red spruce from "
         "Virginia - opening the holiday season.",
         icon_tree),
    ]
    cell_w = (RIGHT - MARGIN - 24) // 2
    cell_h = 238
    for idx, (kicker, headline, body, icon) in enumerate(stories):
        col = idx % 2
        row = idx // 2
        x0 = MARGIN + col * (cell_w + 24)
        y0 = 466 + row * (cell_h + 16)
        c.text(x0, y0, kicker, 2, RED)
        icon(c, x0 + 6, y0 + 34, 96)
        hx = x0 + 122
        hy = y0 + 34
        # Headline, wrapped to the space right of the icon.
        words = headline.split()
        lines = []
        cur = ""
        for w in words:
            trial = (cur + " " + w).strip()
            if text_width(trial, 3) <= cell_w - 122:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        for line in lines:
            c.text(hx, hy, line, 3, INK)
            hy += 26
        by = y0 + 150
        c.wrap(x0, by, body, 2, cell_w, INK)
        if row == 0:
            c.hline(MARGIN, RIGHT, y0 + cell_h + 6, INK, 1)
        if col == 0:
            c.vline(x0 + cell_w + 11, y0, y0 + cell_h - 8, GREY, 1)

    # ---- Footer. ----
    c.hline(MARGIN, RIGHT, 962, INK, 3)
    c.text_centred(WIDTH // 2, 972,
                   "SOURCES: BBC - TECHCRUNCH - FOX 5 - DAWN - AP", 1, GREY)
    c.text_centred(WIDTH // 2, 992,
                   "ONE PAGE. FIVE STORIES. THE WORLD, 4 DECEMBER 2026.",
                   2, INK)
    return c


# ---------------------------------------------------------------------------
# Entry point: render the front page and write /output/entry.png.
# ---------------------------------------------------------------------------

def main(argv):
    local = "--local" in argv
    if local:
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "assets")
    else:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")

    canvas = draw_front_page()
    data = encode_png(canvas)
    with open(out_path, "wb") as f:
        f.write(data)

    # Validate what was written: a whole PNG, 1024x1024, at most 1 MiB.
    with open(out_path, "rb") as f:
        written = f.read()
    size = png_size(written)
    problems = []
    if size is None:
        problems.append("entry.png is not a PNG")
    elif size != (WIDTH, HEIGHT):
        problems.append("entry.png is %dx%d, expected %dx%d"
                        % (size[0], size[1], WIDTH, HEIGHT))
    if len(written) > MAX_BYTES:
        problems.append("entry.png is %d bytes (max %d)"
                        % (len(written), MAX_BYTES))
    if written != data:
        problems.append("bytes on disk differ from bytes rendered")
    if problems:
        for p in problems:
            print("main.py: " + p, file=sys.stderr)
        return 1
    print("wrote %s (%d bytes, %dx%d)"
          % (out_path, len(written), WIDTH, HEIGHT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))


