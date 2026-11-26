#!/usr/bin/env python3
"""news-image-20261126 v3: one-day world news image, drawn with stdlib only.

A newspaper front page for Thursday 26 November 2026: one lead story, twelve
cards and twenty-three one-line briefs -- 36 verified stories from ten land
regions plus space and the wider world, every caption checked against the
day's reporting. Writes a single 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png.
Fully deterministic: no clock, no randomness, no network, no files read.
"""

import math
import os
import struct
import zlib
from binascii import crc32

PAGE_W = 1024
PAGE_H = 1024

# ---- palette: night sky over warm paper, restrained navy / red / teal ----
PAPER = (247, 243, 234)
INK = (22, 26, 36)
BODY = (54, 58, 68)
NAVY = (24, 44, 84)
NIGHT = (16, 28, 56)
NIGHT_MID = (26, 44, 82)
NIGHT_LT = (46, 68, 112)
RED = (178, 34, 34)
RED_L = (205, 70, 55)
TEAL = (14, 122, 110)
TEAL_LT = (64, 164, 152)
GOLD = (184, 138, 28)
GOLD_L = (214, 168, 60)
MOON = (232, 196, 90)
STAR = (255, 244, 200)
OCEAN = (28, 96, 128)
LAND = (86, 148, 92)
SLATE = (88, 102, 122)
SLATE_D = (58, 70, 92)
SKY = (196, 214, 228)
WHITE = (255, 255, 255)
GREY = (120, 118, 112)

# ---- 5x7 bitmap font, "X" marks an inked pixel, "." an empty one ----
# Each glyph is 7 rows of 5 characters, drawn top to bottom.
GLYPHS = {
    "A": (".XXX.", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"),
    "B": ("XXXX.", "X...X", "X...X", "XXXX.", "X...X", "X...X", "XXXX."),
    "C": (".XXX.", "X...X", "X....", "X....", "X....", "X...X", ".XXX."),
    "D": ("XXXX.", "X...X", "X...X", "X...X", "X...X", "X...X", "XXXX."),
    "E": ("XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"),
    "F": ("XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "X...."),
    "G": (".XXX.", "X...X", "X....", "X..XX", "X...X", "X...X", ".XXXX"),
    "H": ("X...X", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"),
    "I": (".XXX.", "..X..", "..X..", "..X..", "..X..", "..X..", ".XXX."),
    "J": ("..XXX", "...X.", "...X.", "...X.", "...X.", "X..X.", ".XX.."),
    "K": ("X...X", "X..X.", "X.X..", "XX...", "X.X..", "X..X.", "X...X"),
    "L": ("X....", "X....", "X....", "X....", "X....", "X....", "XXXXX"),
    "M": ("X...X", "XX.XX", "X.X.X", "X.X.X", "X...X", "X...X", "X...X"),
    "N": ("X...X", "XX..X", "X.X.X", "X..XX", "X...X", "X...X", "X...X"),
    "O": (".XXX.", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."),
    "P": ("XXXX.", "X...X", "X...X", "XXXX.", "X....", "X....", "X...."),
    "Q": (".XXX.", "X...X", "X...X", "X...X", "X.X.X", "X..X.", ".XX.X"),
    "R": ("XXXX.", "X...X", "X...X", "XXXX.", "X.X..", "X..X.", "X...X"),
    "S": (".XXXX", "X....", "X....", ".XXX.", "....X", "....X", "XXXX."),
    "T": ("XXXXX", "..X..", "..X..", "..X..", "..X..", "..X..", "..X.."),
    "U": ("X...X", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."),
    "V": ("X...X", "X...X", "X...X", "X...X", "X...X", ".X.X.", "..X.."),
    "W": ("X...X", "X...X", "X...X", "X.X.X", "X.X.X", "XX.XX", "X...X"),
    "X": ("X...X", "X...X", ".X.X.", "..X..", ".X.X.", "X...X", "X...X"),
    "Y": ("X...X", "X...X", ".X.X.", "..X..", "..X..", "..X..", "..X.."),
    "Z": ("XXXXX", "....X", "...X.", "..X..", ".X...", "X....", "XXXXX"),
    "0": (".XXX.", "X...X", "X..XX", "X.X.X", "XX..X", "X...X", ".XXX."),
    "1": ("..X..", ".XX..", "..X..", "..X..", "..X..", "..X..", ".XXX."),
    "2": (".XXX.", "X...X", "....X", "...X.", "..X..", ".X...", "XXXXX"),
    "3": ("XXXXX", "...X.", "..X..", "...X.", "....X", "X...X", ".XXX."),
    "4": ("...X.", ".XX..", ".X.X.", "X..X.", "XXXXX", "...X.", "...X."),
    "5": ("XXXXX", "X....", "XXXX.", "....X", "....X", "X...X", ".XXX."),
    "6": ("..XX.", ".X...", "X....", "XXXX.", "X...X", "X...X", ".XXX."),
    "7": ("XXXXX", "....X", "...X.", "..X..", ".X...", ".X...", ".X..."),
    "8": (".XXX.", "X...X", "X...X", ".XXX.", "X...X", "X...X", ".XXX."),
    "9": (".XXX.", "X...X", "X...X", ".XXXX", "....X", "...X.", ".XX.."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".XX..", ".XX.."),
    ",": (".....", ".....", ".....", ".....", ".XX..", "..X..", ".X..."),
    "'": ("..X..", "..X..", ".X...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", ".XXX.", ".....", ".....", "....."),
    ":": (".....", ".XX..", ".XX..", ".....", ".XX..", ".XX..", "....."),
    ";": (".....", ".XX..", ".XX..", ".....", ".XX..", "..X..", ".X..."),
    "!": ("..X..", "..X..", "..X..", "..X..", "..X..", ".....", "..X.."),
    "?": (".XXX.", "X...X", "....X", "...X.", "..X..", ".....", "..X.."),
    "(": ("...X.", "..X..", ".X...", ".X...", ".X...", "..X..", "...X."),
    ")": (".X...", "..X..", "...X.", "...X.", "...X.", "..X..", ".X..."),
    "/": ("....X", "....X", "...X.", "..X..", ".X...", "X....", "X...."),
    "&": (".XX..", "X..X.", "X.X..", ".X...", "X.X.X", "X..X.", ".XX.X"),
    "%": ("XX..X", "XX..X", "...X.", "..X..", ".X...", "X..XX", "X..XX"),
    "+": (".....", "..X..", "..X..", "XXXXX", "..X..", "..X..", "....."),
    "$": ("..X..", ".XXXX", "X.X..", ".XXX.", "..X.X", "XXXX.", "..X.."),
    '"': (".X.X.", ".X.X.", ".X.X.", ".....", ".....", ".....", "....."),
    "=": (".....", ".....", "XXXXX", ".....", "XXXXX", ".....", "....."),
    "*": (".....", "..X..", "X.X.X", ".XXX.", "X.X.X", "..X..", "....."),
    "<": ("...X.", "..X..", ".X...", "X....", ".X...", "..X..", "...X."),
    ">": (".X...", "..X..", "...X.", "....X", "...X.", "..X..", ".X..."),
    "#": (".X.X.", ".X.X.", "XXXXX", ".X.X.", "XXXXX", ".X.X.", ".X.X."),
    "@": (".XXX.", "X...X", "X.XXX", "X.X.X", "X.XX.", "X....", ".XXX."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "XXXXX"),
    "[": (".XXX.", ".X...", ".X...", ".X...", ".X...", ".X...", ".XXX."),
    "]": (".XXX.", "...X.", "...X.", "...X.", "...X.", "...X.", ".XXX."),
}

BLANK = (".....",) * 7


def text_width(text, scale):
    """Pixel width of text at the given scale (6 px per character cell)."""
    return len(text) * 6 * scale


def fold(text, width):
    """Greedy word fold into lines of at most `width` characters."""
    lines, cur = [], ""
    for word in text.split():
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= width:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


class Canvas:
    """A plain RGB pixel buffer with small drawing helpers."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))

    def dot(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def outline(self, x, y, w, h, color, thick=1):
        self.rect(x, y, w, thick, color)
        self.rect(x, y + h - thick, w, thick, color)
        self.rect(x, y, thick, h, color)
        self.rect(x + w - thick, y, thick, h, color)

    def stroke(self, x0, y0, x1, y1, color, thick=1):
        """Straight line by linear interpolation (DDA), any thickness."""
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            t = i / float(steps)
            x = int(round(x0 + (x1 - x0) * t))
            y = int(round(y0 + (y1 - y0) * t))
            if thick <= 1:
                self.dot(x, y, color)
            else:
                self.rect(x - thick // 2, y - thick // 2, thick, thick, color)

    def disc(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - half, cy + dy, 2 * half + 1, 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            half = int(rx * (t ** 0.5)) if t > 0 else 0
            self.rect(cx - half, cy + dy, 2 * half + 1, 1, color)

    def polygon(self, points, color):
        """Scanline fill of a simple polygon given as [(x, y), ...]."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / float(y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                xa, xb = int(round(xs[j])), int(round(xs[j + 1]))
                if xb >= xa:
                    self.rect(xa, y, xb - xa + 1, 1, color)

    def starburst(self, cx, cy, r_out, r_in, color, points=5, rot=-90.0):
        pts = []
        for i in range(points * 2):
            r = r_out if i % 2 == 0 else r_in
            ang = math.radians(rot + i * 180.0 / points)
            pts.append((int(cx + r * math.cos(ang)),
                        int(cy + r * math.sin(ang))))
        self.polygon(pts, color)

    def text(self, x, y, s, scale, color):
        """Draw upper-case bitmap text; (x, y) is the top-left corner."""
        cx = x
        for ch in s.upper():
            glyph = GLYPHS.get(ch, BLANK)
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "X":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 6 * scale

    def text_centred(self, cx, y, s, scale, color):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, color)


# ---- flat pictograms, each drawn inside a 30x30 box at (x, y) ----

def icon_chart(cv, x, y, c):
    cv.rect(x + 3, y + 21, 5, 8, c)
    cv.rect(x + 11, y + 15, 5, 14, c)
    cv.rect(x + 19, y + 9, 5, 20, c)
    cv.stroke(x + 2, y + 26, x + 27, y + 3, c, 2)
    cv.polygon([(x + 27, y + 3), (x + 20, y + 3), (x + 27, y + 10)], c)


def icon_flame(cv, x, y, c):
    cv.polygon([(x + 15, y + 1), (x + 24, y + 12), (x + 26, y + 19),
                (x + 21, y + 28), (x + 9, y + 28), (x + 4, y + 19),
                (x + 6, y + 12)], c)
    cv.polygon([(x + 15, y + 12), (x + 20, y + 18), (x + 19, y + 25),
                (x + 11, y + 25), (x + 10, y + 18)], GOLD_L)


def icon_drop(cv, x, y, c):
    cv.polygon([(x + 15, y + 1), (x + 25, y + 16), (x + 23, y + 23),
                (x + 15, y + 29), (x + 7, y + 23), (x + 5, y + 16)], c)
    cv.disc(x + 15, y + 20, 8, c)


def icon_plane(cv, x, y, c):
    cv.polygon([(x + 2, y + 14), (x + 12, y + 11), (x + 24, y + 11),
                (x + 29, y + 14), (x + 24, y + 17), (x + 12, y + 17)], c)
    cv.polygon([(x + 12, y + 11), (x + 17, y + 3), (x + 20, y + 11)], c)
    cv.polygon([(x + 16, y + 17), (x + 19, y + 25), (x + 22, y + 17)], c)
    cv.polygon([(x + 2, y + 14), (x + 6, y + 8), (x + 9, y + 13)], c)


def icon_flag(cv, x, y, c):
    cv.rect(x + 4, y + 2, 3, 27, INK)
    cv.polygon([(x + 7, y + 3), (x + 27, y + 7), (x + 7, y + 13)], c)
    cv.disc(x + 5, y + 2, 2, GOLD)


def icon_rocket(cv, x, y, c):
    cv.polygon([(x + 15, y + 1), (x + 22, y + 12), (x + 22, y + 20),
                (x + 8, y + 20), (x + 8, y + 12)], c)
    cv.disc(x + 15, y + 12, 3, INK)
    cv.polygon([(x + 8, y + 16), (x + 2, y + 24), (x + 8, y + 22)], c)
    cv.polygon([(x + 22, y + 16), (x + 28, y + 24), (x + 22, y + 22)], c)
    cv.polygon([(x + 12, y + 21), (x + 18, y + 21), (x + 15, y + 29)],
               GOLD_L)


def icon_court(cv, x, y, c):
    cv.polygon([(x + 1, y + 8), (x + 15, y + 1), (x + 29, y + 8)], c)
    cv.rect(x + 4, y + 11, 3, 12, c)
    cv.rect(x + 13, y + 11, 3, 12, c)
    cv.rect(x + 22, y + 11, 3, 12, c)
    cv.rect(x + 1, y + 24, 28, 2, c)
    cv.rect(x, y + 27, 30, 2, c)


def icon_star(cv, x, y, c):
    cv.starburst(x + 15, y + 15, 14, 6, c)


def icon_shield(cv, x, y, c):
    cv.polygon([(x + 2, y + 2), (x + 28, y + 2), (x + 28, y + 14),
                (x + 15, y + 29), (x + 2, y + 14)], c)
    cv.stroke(x + 8, y + 14, x + 13, y + 20, INK, 3)
    cv.stroke(x + 13, y + 20, x + 23, y + 8, INK, 3)


def icon_globe(cv, x, y, c):
    cv.disc(x + 15, y + 15, 14, c)
    cv.ellipse(x + 15, y + 15, 6, 14, TEAL)
    cv.stroke(x + 1, y + 15, x + 29, y + 15, TEAL, 1)
    cv.ellipse(x + 15, y + 8, 13, 3, TEAL)
    cv.ellipse(x + 15, y + 22, 13, 3, TEAL)


def icon_sat(cv, x, y, c):
    cv.rect(x + 12, y + 12, 7, 7, c)
    cv.rect(x + 2, y + 13, 8, 5, c)
    cv.rect(x + 21, y + 13, 8, 5, c)
    cv.stroke(x + 15, y + 12, x + 19, y + 4, c, 2)
    cv.disc(x + 20, y + 4, 2, GOLD)


def cloud(cv, x, y, w, color):
    """A puffy storm cloud: a filled mass with a bumpy top, rounded base."""
    cv.ellipse(x + w // 2, y + 12, w // 2, 13, color)
    cv.disc(x + w // 4, y + 6, 13, color)
    cv.disc(x + w // 2, y, 16, color)
    cv.disc(x + 3 * w // 4, y + 6, 13, color)
    cv.disc(x + 10, y + 14, 9, color)
    cv.disc(x + w - 10, y + 14, 9, color)


def _stars(cv, x0, y0, x1, y1, count, seed):
    """Fixed star field from a tiny linear generator (deterministic)."""
    s = seed
    for i in range(count):
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        sx = x0 + 8 + (s % (x1 - x0 - 16))
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        sy = y0 + 4 + (s % (y1 - y0 - 12))
        col = STAR if i % 4 else MOON
        cv.rect(sx, sy, 2, 2, col)


def draw_night_scene(cv, x0, y0, x1, y1):
    """The lead scene: a storm night over the world -- globe, crescent
    moon, lightning, skyline, parade balloon and a rising rocket."""
    # --- night sky in three bands, stars above ---
    cv.rect(x0, y0, x1 - x0, 48, NIGHT)
    cv.rect(x0, y0 + 48, x1 - x0, 52, NIGHT_MID)
    cv.rect(x0, y0 + 100, x1 - x0, y1 - y0 - 100, NIGHT_LT)
    _stars(cv, x0, y0, x1, y0 + 92, 42, 26)
    # --- crescent moon, top right ---
    cv.disc(908, 122, 22, MOON)
    cv.disc(899, 117, 20, NIGHT)
    # --- the globe, left of centre, storm cloud sweeping over it ---
    cv.disc(300, 172, 60, (176, 198, 220))
    cv.disc(300, 172, 58, OCEAN)
    cv.ellipse(282, 152, 14, 8, LAND)
    cv.ellipse(318, 186, 16, 9, LAND)
    cv.ellipse(296, 176, 8, 12, LAND)
    cv.ellipse(322, 150, 7, 5, LAND)
    cv.stroke(300, 114, 300, 230, TEAL_LT, 1)
    cv.stroke(242, 172, 358, 172, TEAL_LT, 1)
    cloud(cv, 228, 104, 150, SLATE_D)
    for rx in range(240, 380, 24):
        cv.stroke(rx, 138, rx - 8, 154, SLATE, 2)
    # --- lightning over the middle of the sky ---
    bolt = [(560, 100), (574, 120), (564, 124), (580, 142),
            (568, 146), (586, 166)]
    for a, b in zip(bolt, bolt[1:]):
        cv.stroke(a[0], a[1], b[0], b[1], GOLD_L, 3)
    # --- skyline along the bottom, windows lit ---
    heights = [26, 40, 20, 48, 30, 44, 24, 38, 28, 46, 22, 36]
    bx = x0
    bw = (x1 - x0) // len(heights)
    for i, bh in enumerate(heights):
        top = y1 - bh
        cv.rect(bx, top, bw - 6, bh, NAVY)
        for wy in range(top + 8, y1 - 6, 14):
            for wx in range(bx + 7, bx + bw - 12, 14):
                if (wx + wy) % 47 == 0:
                    cv.rect(wx, wy, 4, 5, GOLD_L)
        bx += bw
    # --- parade balloon, right of centre, ropes and basket ---
    cv.ellipse(770, 140, 36, 24, RED)
    cv.ellipse(770, 140, 27, 17, RED)
    cv.ellipse(758, 134, 7, 12, RED_L)
    cv.stroke(744, 158, 756, 172, INK, 2)
    cv.stroke(796, 158, 784, 172, INK, 2)
    cv.rect(754, 172, 28, 12, GOLD)
    cv.rect(754, 172, 28, 3, GOLD_L)
    # --- small rocket climbing past the skyline ---
    cv.polygon([(648, 196), (656, 172), (664, 196)], WHITE)
    cv.disc(656, 184, 3, INK)
    cv.polygon([(648, 192), (642, 202), (648, 199)], WHITE)
    cv.polygon([(664, 192), (670, 202), (664, 199)], WHITE)
    cv.polygon([(652, 198), (660, 198), (656, 210)], GOLD_L)


# ---- verified stories for Thursday 26 November 2026 ----
# Every fact below was checked against the day's reporting (BBC, Reuters,
# AP, One Turn's 26 Nov digest updated through the day, the Reuters world
# news summary, the Morning Brief's 26 Nov edition and wire roundups).
# Numbers are the figures those reports gave on 26 November.
# Date rule: kept only stories whose key development was reported on
# 26 November 2026 (UTC) or happened that day; late-25-Nov items are kept
# only where they led the 26 Nov digests, as with the Cairo fire and the
# Pakistan spaceflight. COP31 (ended 22 Nov) and the H-6 flight (21 Nov)
# are not shown. Numbers corrected from earlier reports: Cairo fire
# 31 killed / 21 hurt; Indonesia mine flood 13 dead; Colombia hostages 76.

LEAD_HEADLINE = "STORM STOPS THE PARADE"
LEAD_BODY = (
    "A POWERFUL THANKSGIVING STORM BATTERS THE EAST COAST WITH GUSTS TO 60 MPH. "
    "MACY'S 100TH PARADE MOVES TO SATURDAY, A FIRST IN ITS HISTORY."
)

# (tag, tag colour, headline, body, pictogram)
CARDS = [
    ("TRADE", NAVY, "US PROPOSES NEW TARIFFS",
     "14 PARTNERS; INDIA 25%.", icon_chart),
    ("EGYPT", RED, "CAIRO TANKER FIRE KILLS 31",
     "TANKER BURSTS INTO FLAMES; 21 HURT.", icon_flame),
    ("GULF", RED, "HOUTHIS HIT SAUDI OIL SITES",
     "TANURA REFINERY HIT, OIL NEAR $95.", icon_drop),
    ("UKRAINE", NAVY, "UKRAINE HITS RUSSIAN AIRBASE",
     "FIVE JETS DAMAGED; KYIV MALL HIT.", icon_plane),
    ("IRAN", TEAL, "US TELLS CITIZENS: LEAVE IRAN",
     "HOSTILITIES COULD ESCALATE FAST.", icon_flag),
    ("SPACE", NAVY, "FIRST PAKISTANI IN SPACE",
     "ZEESHAN ALI ABOARD SHENZHOU-24.", icon_rocket),
    ("JUSTICE", RED, "HUAWEI FOUND GUILTY",
     "CONVICTED ON 10 OF 12 COUNTS.", icon_court),
    ("KOREA", RED, "KIM VOWS MORE NUKES",
     "WIDER NUCLEAR DEPLOYMENT.", icon_star),
    ("COLOMBIA", TEAL, "76 HOSTAGES FREED",
     "17-HOUR SIEGE ENDS, 1 DEAD.", icon_shield),
    ("PACIFIC", TEAL, "AUSTRALIA-SOLOMONS PACT",
     "NO FOREIGN BASES; CANBERRA LEADS.", icon_globe),
    ("TECH", NAVY, "SPACEX WINS 1M SATELLITES",
     "MUSK PLEDGES 2 SHARES PER CHILD.", icon_sat),
    ("MARKETS", NAVY, "NASDAQ NEARS BEAR MARKET",
     "AI STOCKS SLIDE; NVIDIA DOWN.", icon_chart),
]

# Twenty-three one-line briefs, each at most 38 characters so it fits its
# column at scale 2. Column one holds the first 12, column two the rest.
BRIEFS = [
    "GAZA: ISRAELI STRIKES KILL NINE",
    "NETANYAHU: JUDGES URGE CASE DROPPED",
    "DR CONGO: EBOLA CASES PASS 12,000",
    "NIGERIA: MILITANTS KILL AT LEAST 30",
    "S. AFRICA: RAMAPHOSA REPORT THROWN OUT",
    "UK: NET MIGRATION FALLS TO 77,000",
    "UK: ENERGY BILLS TO RISE 26% IN JAN",
    "GERMANY: 2 HELD OVER SYNAGOGUE PLOT",
    "POLAND: NO-FLY ZONE NEAR UKRAINE",
    "SPAIN: SNAP VOTE SUNDAY, RIGHT AHEAD",
    "RUSSIA: LEAK PUTS WAR DEAD AT 490,000",
    "CHINA: SHANGHAI PARTY CHIEF PROBED",
    "S. KOREA: BANK RAISES RATE TO 3.25%",
    "INDONESIA: GOLD MINE FLOOD KILLS 13",
    "BANGKOK: REFINERY FIRE INJURES NINE",
    "BANGLADESH: GARMENT WAGE UP 36%",
    "NEPAL: 213 INDIANS PRESUMED DEAD",
    "INDIA: HASINA RETURN ROW WITH DHAKA",
    "AUSTRALIA: TO MISS 2035 CLIMATE GOAL",
    "CLIMATE: 6 DAYS PAST 2C, A FIRST",
    "SPACE: EARTH GAINS 6-FT MINI MOON",
    "MUSIC: DURAN DURAN GUITARIST DIES, 65",
    "SENEGAL GET AFCON TROPHY BACK",
]

STORY_TOTAL = 1 + len(CARDS) + len(BRIEFS)


def draw_masthead(cv):
    cv.rect(0, 0, PAGE_W, 80, NAVY)
    cv.rect(0, 80, PAGE_W, 4, GOLD)
    cv.text_centred(PAGE_W // 2, 12, "THE WORLD TODAY", 5, WHITE)
    cv.text(24, 54, "WORLD EDITION", 2, GOLD_L)
    cv.text_centred(PAGE_W // 2, 54, "THURSDAY 26 NOVEMBER 2026", 2, GOLD_L)
    cv.text(PAGE_W - 24 - text_width("36 STORIES", 2), 54,
            "36 STORIES", 2, GOLD_L)


def draw_lead(cv):
    draw_night_scene(cv, 24, 92, 1000, 246)
    # --- headline and body below the scene ---
    cv.rect(24, 254, 6, 56, RED)
    cv.text(40, 254, LEAD_HEADLINE, 3, INK)
    body_lines = fold(LEAD_BODY, 78)
    by = 280
    for line in body_lines:
        cv.text(40, by, line, 2, INK)
        by += 18


def draw_grid(cv):
    gx, gy = 24, 326
    cw, ch = 238, 112
    gapx, gapy = 8, 8
    for idx, (tag, color, headline, body, icon) in enumerate(CARDS):
        col, row = idx % 4, idx // 4
        x = gx + col * (cw + gapx)
        y = gy + row * (ch + gapy)
        cv.rect(x, y, cw, ch, WHITE)
        cv.outline(x, y, cw, ch, GREY, 1)
        # coloured tag bar with the pictogram at its right end
        cv.rect(x, y, cw, 30, color)
        cv.text(x + 10, y + 8, tag, 2, WHITE)
        icon(cv, x + cw - 32, y, WHITE)
        # headline, up to 2 lines
        hy = y + 36
        for line in fold(headline, 18)[:2]:
            cv.text(x + 10, hy, line, 2, INK)
            hy += 16
        # body, up to 2 lines
        by = y + 72
        for line in fold(body, 18)[:2]:
            cv.text(x + 10, by, line, 2, BODY)
            by += 16


def draw_briefs(cv):
    # header band
    cv.rect(0, 688, PAGE_W, 24, NAVY)
    cv.rect(0, 712, PAGE_W, 3, GOLD)
    cv.text(24, 694, "ALSO TODAY: 23 MORE STORIES", 2, GOLD_L)
    cv.text(PAGE_W - 24 - text_width("ALL REPORTED 26 NOV 2026", 2), 694,
            "ALL REPORTED 26 NOV 2026", 2, GOLD_L)
    # two columns of one-line briefs, 12 lines then 11
    col_x = (24, 520)
    for i, line in enumerate(BRIEFS):
        col = 0 if i < 12 else 1
        row = i if i < 12 else i - 12
        x = col_x[col]
        y = 724 + row * 17
        cv.rect(x, y + 3, 8, 8, GOLD)
        cv.text(x + 16, y, line, 2, INK)


def draw_footer(cv):
    cv.rect(0, 946, PAGE_W, 2, GOLD)
    cv.text_centred(PAGE_W // 2, 958,
                    "36 STORIES - 10 REGIONS - 15 FIELDS "
                    "- THURSDAY 26 NOVEMBER 2026", 2, BODY)


def build_image():
    cv = Canvas(PAGE_W, PAGE_H, PAPER)
    draw_masthead(cv)
    draw_lead(cv)
    draw_grid(cv)
    draw_briefs(cv)
    draw_footer(cv)
    return cv


# ---- PNG writer: pure stdlib, fully deterministic ----

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    row_bytes = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter type 0 (None) for every scanline
        start = y * row_bytes
        raw += cv.px[start:start + row_bytes]
    comp = zlib.compress(bytes(raw), 9)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", comp)
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
    os.makedirs(out_dir, exist_ok=True)
    cv = build_image()
    write_png(cv, os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
