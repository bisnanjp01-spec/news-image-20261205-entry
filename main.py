#!/usr/bin/env python3
"""news-image-20261205-entry.

Draws one 1024x1024 PNG summing up Saturday 5 December 2026 world news:
47 stories, 10 regions, 15 fields, 13 scenes, 10 marked places on a world
map strip, and a UTC daypart timeline.

Pure Python 3 standard library only (zlib + struct PNG encoder written
here, 5x7 bitmap font drawn by hand). No network, no randomness, no clock:
two runs write byte-identical PNG files.

Usage:
    MAKEFUN_OUTPUT_DIR=out python3 main.py   # writes out/entry.png
    python3 main.py                           # writes /output/entry.png
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)   # light paper background
CARD = (255, 255, 255)    # story / panel cards
INK = (26, 26, 26)        # dark ink text
MUTED = (96, 96, 88)      # secondary text
LINE = (200, 192, 172)    # hairlines
NAVY = (20, 33, 61)       # header band
NAVY_TEXT = (247, 243, 232)
GOLD = (212, 175, 55)     # header rule
SEA = (198, 222, 232)     # map sea
LAND = (186, 198, 178)    # map land
RED = (196, 58, 48)       # map pins / alerts

# One accent colour per region, in region order.
ACCENTS = [
    (196, 58, 48),    # North America - red
    (214, 122, 31),   # Latin America - orange
    (31, 93, 140),    # Europe - blue
    (90, 60, 140),    # Russia & Ukraine - purple
    (178, 132, 0),    # Middle East - ochre
    (31, 140, 90),    # Africa - green
    (200, 60, 110),   # South Asia - magenta
    (0, 130, 140),    # East Asia - teal
    (110, 140, 31),   # SE Asia & Oceania - olive
    (70, 70, 70),     # Global - charcoal
]

# ------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 cells; '#' is ink, '.' is empty.
FONT = {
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
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "00100", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '\u00a3': ("00110", "01000", "01000", "01110", "01000", "01000", "11111"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '\u2022': ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
}

CHAR_W = 6  # advance per character, in font units (5 glyph + 1 space)


def text_width(s, scale):
    return len(s) * CHAR_W * scale


# -------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.pix = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.pix), 3):
            self.pix[i] = r
            self.pix[i + 1] = g
            self.pix[i + 2] = b

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.pix[i], self.pix[i + 1], self.pix[i + 2] = color

    def fill_rect(self, x, y, w, h, color):
        x0 = max(x, 0)
        y0 = max(y, 0)
        x1 = min(x + w, self.w)
        y1 = min(y + h, self.h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.pix[i] = r
                self.pix[i + 1] = g
                self.pix[i + 2] = b

    def hline(self, x0, x1, y, color):
        if x1 < x0:
            x0, x1 = x1, x0
        self.fill_rect(x0, y, x1 - x0 + 1, 1, color)

    def vline(self, x, y0, y1, color):
        if y1 < y0:
            y0, y1 = y1, y0
        self.fill_rect(x, y0, 1, y1 - y0 + 1, color)

    def rect(self, x, y, w, h, color):
        self.hline(x, x + w - 1, y, color)
        self.hline(x, x + w - 1, y + h - 1, color)
        self.vline(x, y, y + h - 1, color)
        self.vline(x + w - 1, y, y + h - 1, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.hline(cx - dx, cx + dx, cy + dy, color)

    def ring(self, cx, cy, r, color):
        # 1px outline circle
        steps = max(8, r * 8)
        for i in range(steps):
            import math
            a = 2 * math.pi * i / steps
            self.set(cx + int(r * math.cos(a)), cy + int(r * math.sin(a)), color)

    def fill_poly(self, pts, color):
        ys = [p[1] for p in pts]
        lo = max(min(ys), 0)
        hi = min(max(ys), self.h - 1)
        n = len(pts)
        for y in range(lo, hi + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(xs[i]), int(xs[i + 1]), y, color)

    def fill_triangle(self, x0, y0, x1, y1, x2, y2, color):
        self.fill_poly([(x0, y0), (x1, y1), (x2, y2)], color)

    def text(self, x, y, s, scale, color):
        cx = x
        for ch in s:
            glyph = FONT.get(ch)
            if glyph is not None:
                for row in range(7):
                    bits = glyph[row]
                    for col in range(5):
                        if bits[col] == '1':
                            self.fill_rect(cx + col * scale, y + row * scale,
                                           scale, scale, color)
            cx += CHAR_W * scale
        return cx

    def text_centered(self, cx, y, s, scale, color):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, color)


# -------------------------------------------------------------- stories
# (region name, fields line, [story labels]) — every label is a story
# dated to 5 December 2026. Accent on GONZALEZ dropped for the bitmap font.
REGIONS = [
    ("NORTH AMERICA", "CONFLICT JUSTICE POLITICS BUSINESS CLIMATE", [
        "F-16 DOWN NEAR HORMUZ; PILOT RESCUED",
        "BOLTON JAILED 6 MONTHS",
        "FORT HOOD EXECUTION CLEARED",
        "WALTZ NAMED PRESS SECRETARY",
        "TRUMP SIGNS 63 PARDONS",
        "NVIDIA DELAYS 10-Q",
        "STORMS SNARL US HOLIDAY TRAVEL",
    ]),
    ("LATIN AMERICA", "POLITICS HEALTH", [
        "GONZALEZ RETURNS TO VENEZUELA",
        "LEAFLET DROP OVER HAVANA",
        "NEWBORN FOUND IN HOSPITAL WASTE",
    ]),
    ("EUROPE", "DIPLOMACY TECHNOLOGY ECONOMY CRIME BUSINESS", [
        "UK, FRANCE CALL TRANSCRIPT FAKE",
        "KING CHARLES SETS AI PRINCIPLES",
        "\u00a31.2BN FOR MINERS' PENSIONS",
        "STUDENT JAILED FOR LIFE",
        "THE ECONOMIST: CHINA MAKES ALL",
    ]),
    ("RUSSIA & UKRAINE", "CONFLICT DIPLOMACY", [
        "DRONE STRIKES CLAIM LIVES",
        "KYIV MALL STRIKE KILLS 4",
        "SAROV BLAST KILLS 5",
        "ABU DHABI TALKS END, NO DEAL",
    ]),
    ("MIDDLE EAST", "DIPLOMACY POLITICS CRIME CONFLICT CULTURE CLIMATE", [
        "IRAN READY FOR DIALOGUE",
        "TRUMP: NO IRAN DEAL NEEDED",
        "HACKERS HIT US JAILS",
        "ISRAEL KILLS 6 NEAR SYRIA ZONE",
        "TAYBEH LIGHTS CHRISTMAS TREE",
        "GAZA CAMPS FLOOD IN WINTER RAIN",
    ]),
    ("AFRICA", "MIGRATION ENERGY", [
        "23 MIGRANTS DIE OFF TUNISIA",
        "KENYA PUMPS FIRST OIL",
        "S AFRICA WEIGHS NUCLEAR CASH",
    ]),
    ("SOUTH ASIA", "ECONOMY SCIENCE SPORT POLITICS CONFLICT", [
        "RBI HIKES RATE TO 6%",
        "CHEETAH BIRTHS 4 CUBS",
        "NARANG LEADS OLYMPIC BODY",
        "GUKESH DRAWS GAME 7",
        "HASINA PLANS TO RETURN",
        "HOSTAGES AT REKO DIQ MINE",
    ]),
    ("EAST ASIA", "JUSTICE DIPLOMACY TECHNOLOGY", [
        "3 GUILTY IN CHOI MURDER",
        "JOSHUA WONG APPEALS 10 YEARS",
        "CHINA JAILS US RESEARCHER",
        "TESLA FSD LANDS IN CHINA",
        "NVIDIA 'WILLFUL BLINDNESS'",
    ]),
    ("SE ASIA & OCEANIA", "CONFLICT CULTURE CRIME SPORT", [
        "PAPUA RIOTS KILL 64",
        "VILLAGERS CARRY A HOUSE",
        "MALL SHOOTING IN THAILAND",
        "PALLISTER'S FREESTYLE TREBLE",
        "EHI OGHAE, 15, SETS 200M MARK",
    ]),
    ("GLOBAL", "ENERGY ECONOMY", [
        "OIL TUMBLES TO $90",
        "BITCOIN SLIPS UNDER $50K",
        "LAGARDE TO LEAD WEF",
    ]),
]

# (name, lon, lat, label dx, label dy) — label offset from the pin.
CITIES = [
    ("WASHINGTON", -77, 39, 8, -3),
    ("CARACAS", -66, 10, 8, -3),
    ("LONDON", 0, 51, 8, -10),
    ("KYIV", 30, 50, 8, -3),
    ("TEHRAN", 51, 35, 8, -3),
    ("TUNIS", 10, 36, -34, 8),
    ("NAIROBI", 36, -1, 8, -3),
    ("NEW DELHI", 77, 28, 8, -3),
    ("HONG KONG", 114, 22, 8, -3),
    ("JAKARTA", 106, -6, -50, 8),
]

# (daypart label, sub-label) for the UTC timeline strip.
DAYPARTS = [
    ("00-06 UTC", "OVERNIGHT"),
    ("06-12 UTC", "MORNING"),
    ("12-18 UTC", "AFTERNOON"),
    ("18-24 UTC", "EVENING"),
]

# 13 scenes: (caption line 1, caption line 2, kind key).
SCENES = [
    ("F-16 DOWN NEAR HORMUZ", "PILOT RESCUED", "jet"),
    ("COURTROOM GAVEL", "BOLTON JAILED", "gavel"),
    ("KYIV SKYLINE", "MALL STRIKE", "kyiv"),
    ("GAZA CAMPS FLOOD", "WINTER RAIN", "gaza"),
    ("TAYBEH TREE LIT", "CHRISTMAS", "tree"),
    ("CHEETAH + 4 CUBS", "KUNO, INDIA", "cheetah"),
    ("CHESS: GUKESH", "DRAWS GAME 7", "chess"),
    ("BUGIS HOUSE CARRIED", "S. SULAWESI", "house"),
    ("LEAFLETS OVER HAVANA", "STUNT FILMED", "leaflets"),
    ("KENYA FIRST OIL", "LOKICHAR", "oil"),
    ("RBI HIKES TO 6%", "INDIA", "bank"),
    ("RESCUE BOAT", "OFF TUNISIA", "boat"),
    ("ASTRONAUT RUNS", "MARATHON IN ORBIT", "iss"),
]


# -------------------------------------------------------------- sections
def draw_header(c):
    c.fill_rect(0, 0, W, 104, NAVY)
    c.text_centered(W // 2, 10, "SATURDAY 5 DECEMBER 2026", 3, NAVY_TEXT)
    c.text_centered(W // 2, 40, "THE WORLD IN ONE DAY", 2, GOLD)
    c.text_centered(W // 2, 64, "47 STORIES  \u2022  10 REGIONS  \u2022  15 FIELDS  \u2022  13 SCENES", 1, NAVY_TEXT)
    c.text_centered(W // 2, 78, "ALL STORIES DATED 5 DECEMBER 2026", 1, (170, 180, 200))
    c.fill_rect(32, 96, W - 64, 2, GOLD)


def draw_region_column(c, regions, x, y):
    col_w = 488
    for idx, (name, fields, stories) in regions:
        accent = ACCENTS[idx]
        # Region header: accent bar + name, count right-aligned.
        c.fill_rect(x, y, 6, 14, accent)
        c.text(x + 12, y, name, 2, INK)
        count = "%d STORIES" % len(stories)
        c.text(x + col_w - text_width(count, 1), y + 4, count, 1, MUTED)
        y += 16
        # Fields covered by this region.
        c.text(x + 12, y, "FIELDS: " + fields, 1, MUTED)
        y += 11
        # Story lines: accent bullet + label.
        for label in stories:
            c.circle(x + 6, y + 6, 3, accent)
            c.text(x + 14, y, label, 2, INK)
            y += 15
        y += 7  # gap before the next region
    return y


def draw_stories(c):
    left = [(i, REGIONS[i]) for i in range(5)]
    right = [(i, REGIONS[i]) for i in range(5, 10)]
    draw_region_column(c, left, 16, 112)
    draw_region_column(c, right, 520, 112)
    c.hline(16, W - 16, 648, LINE)


# -------------------------------------------------------------- map strip
MAP_X, MAP_Y, MAP_W, MAP_H = 16, 668, 992, 84


def lonlat(lon, lat):
    x = MAP_X + int((lon + 180.0) / 360.0 * MAP_W)
    y = MAP_Y + int((90.0 - lat) / 150.0 * MAP_H)
    return x, y


def draw_map(c):
    c.text(16, 652, "WORLD MAP - 10 PLACES", 1, INK)
    c.text(W - 16 - text_width("WASHINGTON TO JAKARTA", 1), 652,
           "WASHINGTON TO JAKARTA", 1, MUTED)
    c.fill_rect(MAP_X, MAP_Y, MAP_W, MAP_H, SEA)
    c.rect(MAP_X, MAP_Y, MAP_W, MAP_H, LINE)
    # Rough stylised continents (lon, lat) polygons.
    continents = [
        [(-168, 66), (-140, 70), (-125, 71), (-110, 68), (-95, 69), (-85, 66),
         (-76, 62), (-65, 60), (-55, 52), (-60, 47), (-70, 44), (-75, 38),
         (-80, 32), (-85, 29), (-90, 21), (-97, 16), (-94, 17), (-86, 13),
         (-83, 9), (-79, 9), (-92, 15), (-105, 20), (-112, 24), (-117, 32),
         (-125, 40), (-124, 48), (-135, 58), (-152, 60), (-165, 60)],
        [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-77, -12), (-72, -18),
         (-70, -23), (-70, -30), (-72, -37), (-73, -44), (-70, -52),
         (-65, -55), (-68, -50), (-62, -41), (-57, -35), (-48, -28),
         (-41, -23), (-35, -9), (-35, -6), (-44, -3), (-50, 0), (-53, 4),
         (-60, 8), (-68, 11), (-75, 10)],
        [(-10, 36), (-9, 43), (-2, 48), (-4, 49), (0, 51), (3, 53), (8, 57),
         (10, 59), (18, 56), (21, 55), (24, 59), (30, 60), (30, 70),
         (25, 71), (18, 69), (12, 66), (5, 60), (5, 58), (-2, 55), (0, 50),
         (-5, 48), (-9, 43)],
        [(-6, 35), (10, 37), (11, 34), (20, 32), (32, 31), (34, 28),
         (37, 22), (39, 18), (43, 12), (48, 11), (51, 10), (44, 2),
         (40, -4), (40, -10), (36, -18), (32, -26), (28, -33), (19, -35),
         (16, -29), (12, -18), (9, -4), (9, 4), (-8, 5), (-13, 8),
         (-17, 15), (-16, 20), (-15, 27), (-10, 31)],
        [(35, 70), (60, 69), (80, 73), (110, 74), (140, 72), (160, 66),
         (160, 58), (142, 50), (135, 40), (127, 38), (120, 30), (110, 20),
         (105, 8), (100, 6), (95, 15), (90, 22), (85, 20), (80, 13),
         (76, 8), (72, 20), (66, 25), (58, 26), (52, 28), (48, 30),
         (42, 30), (38, 36), (33, 36), (30, 36), (30, 42), (35, 45),
         (40, 50), (45, 55), (40, 60), (35, 65)],
        [(113, -22), (114, -30), (115, -35), (120, -34), (124, -33),
         (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
         (145, -38), (150, -37), (153, -32), (153, -27), (150, -22),
         (146, -19), (142, -11), (140, -17), (136, -15), (135, -12),
         (132, -11), (130, -13), (126, -14), (122, -17), (118, -20)],
    ]
    for poly in continents:
        c.fill_poly([lonlat(lon, lat) for lon, lat in poly], LAND)
    for name, lon, lat, dx, dy in CITIES:
        px, py = lonlat(lon, lat)
        c.circle(px, py, 5, CARD)
        c.circle(px, py, 3, RED)
        c.text(px + dx, py + dy, name, 1, INK)


def draw_timeline(c):
    c.text(16, 762, "5 DECEMBER 2026 - UTC DAYPARTS", 1, INK)
    box_w = 242
    for i, (label, sub) in enumerate(DAYPARTS):
        x = 16 + i * (box_w + 8)
        c.fill_rect(x, 776, box_w, 30, CARD)
        c.rect(x, 776, box_w, 30, LINE)
        c.fill_rect(x, 776, 4, 30, ACCENTS[i])
        c.text_centered(x + box_w // 2, 779, label, 2, INK)
        c.text_centered(x + box_w // 2, 795, sub, 1, MUTED)
    c.hline(16, W - 16, 812, LINE)


# -------------------------------------------------------------- scenes
def scene_jet(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (178, 214, 235))
    c.fill_rect(x, y + h - 14, w, 14, (60, 120, 160))
    c.circle(x + w - 18, y + 10, 7, (255, 214, 90))
    # Jet: fuselage, nose, wings, tail.
    cx, cy = x + w // 2, y + h // 2 - 4
    c.fill_rect(cx - 34, cy - 3, 62, 6, (90, 90, 96))
    c.fill_triangle(cx + 28, cy - 3, cx + 44, cy, cx + 28, cy + 3, (90, 90, 96))
    c.fill_triangle(cx - 6, cy - 3, cx + 8, cy - 18, cx + 14, cy - 3, (120, 120, 126))
    c.fill_triangle(cx - 6, cy + 3, cx + 8, cy + 16, cx + 14, cy + 3, (120, 120, 126))
    c.fill_triangle(cx - 34, cy - 3, cx - 26, cy - 14, cx - 22, cy - 3, (120, 120, 126))
    c.fill_rect(cx - 40, cy - 8, 4, 16, (70, 70, 76))


def scene_gavel(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (232, 222, 198))
    cx, cy = x + w // 2, y + h // 2 - 6
    c.fill_rect(cx - 26, cy + 16, 52, 6, (120, 84, 44))
    c.fill_rect(cx - 22, cy - 6, 30, 10, (96, 62, 30))
    c.line(cx + 8, cy - 1, cx + 34, cy + 14, (96, 62, 30))
    c.line(cx + 9, cy - 2, cx + 35, cy + 13, (96, 62, 30))
    c.circle(cx - 28, cy - 14, 4, GOLD)
    c.circle(cx + 34, cy - 16, 4, GOLD)


def scene_kyiv(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (52, 58, 84))
    c.circle(x + w - 20, y + 12, 8, (240, 220, 160))
    heights = [26, 38, 30, 44, 34, 40, 28]
    bw = w // 7
    for i, hh in enumerate(heights):
        bx = x + i * bw + 2
        c.fill_rect(bx, y + h - hh - 8, bw - 4, hh, (24, 26, 38))
        c.fill_rect(bx + 2, y + h - hh - 8, 2, 3, (240, 200, 90))
    c.circle(x + 30, y + 16, 6, (255, 140, 40))
    c.circle(x + 38, y + 12, 4, (255, 200, 80))
    c.fill_rect(x, y + h - 8, w, 8, (24, 26, 38))


def scene_gaza(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (150, 170, 190))
    c.fill_rect(x, y + h - 20, w, 20, (70, 110, 150))
    for i in range(3):
        tx = x + 12 + i * 38
        ty = y + h - 34
        c.fill_triangle(tx, ty, tx + 16, ty - 18, tx + 32, ty, (240, 238, 225))
        c.fill_rect(tx + 14, ty - 2, 4, 4, (90, 60, 40))
    for i in range(6):
        rx = x + 8 + i * 20
        c.line(rx, y + 6, rx - 3, y + 16, (220, 230, 240))
    c.fill_rect(x, y + h - 20, w, 2, (220, 235, 245))


def scene_tree(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (36, 52, 66))
    cx = x + w // 2
    c.fill_triangle(cx - 26, y + 40, cx, y + 8, cx + 26, y + 40, (24, 120, 60))
    c.fill_triangle(cx - 20, y + 48, cx, y + 22, cx + 20, y + 48, (30, 140, 70))
    c.fill_rect(cx - 4, y + 48, 8, 10, (110, 76, 40))
    c.circle(cx, y + 6, 3, GOLD)
    for ox, oy in ((-12, 30), (10, 26), (-4, 40), (14, 38)):
        c.circle(cx + ox, y + oy, 2, (255, 90, 90) if ox % 2 == 0 else GOLD)
    c.circle(cx - 24, y + 12, 2, (240, 240, 240))
    c.circle(cx + 26, y + 18, 2, (240, 240, 240))


def scene_cheetah(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (238, 220, 160))
    c.fill_rect(x, y + h - 12, w, 12, (200, 170, 100))
    cx, cy = x + w // 2 - 8, y + h // 2 - 4
    c.fill_rect(cx - 22, cy - 6, 44, 14, (210, 170, 90))
    c.circle(cx + 26, cy - 6, 8, (210, 170, 90))
    c.fill_rect(cx - 24, cy + 8, 5, 10, (210, 170, 90))
    c.fill_rect(cx + 16, cy + 8, 5, 10, (210, 170, 90))
    for sx, sy in ((-14, -2), (0, 2), (12, -3), (-4, -5)):
        c.circle(cx + sx, cy + sy, 2, (60, 40, 20))
    for i in range(4):
        kx = x + 8 + i * 12
        ky = y + h - 24
        c.circle(kx, ky, 4, (225, 190, 110))
        c.circle(kx, ky - 3, 1, (60, 40, 20))


def scene_chess(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (240, 232, 210))
    sq = 12
    ox = x + (w - sq * 4) // 2
    oy = y + (h - sq * 4) // 2 - 2
    for r in range(4):
        for col in range(4):
            colr = (245, 245, 240) if (r + col) % 2 == 0 else (40, 40, 44)
            c.fill_rect(ox + col * sq, oy + r * sq, sq, sq, colr)
    c.circle(ox + 6, oy + 6, 4, (196, 58, 48))
    c.circle(ox + 30, oy + 18, 4, (26, 26, 26))
    c.circle(ox + 18, oy + 42, 4, (245, 245, 240))
    c.circle(ox + 42, oy + 30, 4, (26, 26, 26))


def scene_house(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (200, 225, 190))
    c.fill_rect(x, y + h - 12, w, 12, (150, 190, 140))
    cx = x + w // 2
    c.fill_rect(cx - 24, y + 14, 48, 22, (190, 140, 80))
    c.fill_triangle(cx - 30, y + 14, cx, y - 2, cx + 30, y + 14, (140, 70, 40))
    c.fill_rect(cx - 6, y + 24, 12, 12, (90, 50, 30))
    for px in (-22, -8, 8, 22):
        c.vline(cx + px, y + 36, y + h - 14, (110, 76, 40))
    for i in range(4):
        px = cx - 27 + i * 18
        c.circle(px, y + h - 18, 3, (40, 60, 90))


def scene_leaflets(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (170, 200, 225))
    c.circle(x + w - 16, y + 10, 7, (255, 214, 90))
    for i in range(7):
        lx = x + 10 + i * 15
        ly = y + 8 + (i % 3) * 14
        c.fill_rect(lx, ly, 8, 11, (255, 255, 255))
        c.hline(lx + 1, lx + 6, ly + 3, (120, 120, 120))
        c.hline(lx + 1, lx + 6, ly + 6, (120, 120, 120))
    c.fill_rect(x, y + h - 14, w, 14, (90, 110, 130))
    for i in range(4):
        bx = x + 8 + i * 28
        c.fill_rect(bx, y + h - 26, 20, 12, (70, 88, 108))


def scene_oil(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (235, 215, 175))
    c.fill_rect(x, y + h - 10, w, 10, (180, 150, 100))
    cx = x + w // 2
    c.fill_triangle(cx - 26, y + h - 10, cx - 8, y + 14, cx + 6, y + h - 10, (60, 60, 64))
    c.line(cx - 26, y + 18, cx + 34, y + 10, (40, 40, 44))
    c.line(cx - 26, y + 21, cx + 34, y + 13, (40, 40, 44))
    c.fill_rect(cx + 30, y + 10, 10, 8, (40, 40, 44))
    c.vline(cx + 34, y + 18, y + h - 10, (40, 40, 44))
    c.circle(cx + 34, y + h - 16, 4, (30, 30, 34))
    c.circle(x + 16, y + 12, 5, (255, 200, 60))


def scene_bank(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (225, 228, 235))
    cx = x + w // 2
    c.fill_triangle(cx - 34, y + 6, cx, y - 4, cx + 34, y + 6, (120, 130, 145))
    c.fill_rect(cx - 34, y + 6, 68, 4, (90, 100, 115))
    for i in range(4):
        px = cx - 28 + i * 18
        c.fill_rect(px, y + 10, 7, 34, (200, 205, 210))
    c.fill_rect(cx - 36, y + 44, 72, 4, (90, 100, 115))
    c.fill_rect(cx - 40, y + 48, 80, 4, (150, 155, 160))
    c.fill_rect(cx - 8, y + 22, 16, 22, (70, 80, 95))


def scene_boat(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (180, 210, 230))
    c.fill_rect(x, y + h - 18, w, 18, (60, 120, 170))
    cx, cy = x + w // 2, y + h // 2 - 2
    c.fill_rect(cx - 30, cy, 60, 10, (200, 90, 50))
    c.fill_triangle(cx - 30, cy, cx - 18, cy + 12, cx - 30, cy + 12, (200, 90, 50))
    c.fill_rect(cx - 6, cy - 12, 4, 12, (90, 60, 40))
    c.fill_rect(cx + 2, cy - 12, 16, 8, (255, 255, 255))
    for px in (-20, -6, 8, 20):
        c.circle(cx + px, cy - 6, 4, (40, 60, 90))
    c.hline(x + 8, x + w - 8, y + h - 8, (220, 235, 245))
    c.hline(x + 16, x + w - 16, y + h - 4, (220, 235, 245))


def scene_iss(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (16, 20, 44))
    # Earth as a dome capped at the picture area's bottom edge, so the
    # arc never spills into the caption lines below.
    import math
    dome = []
    for deg in range(180, 361, 10):
        a = math.radians(deg)
        dome.append((x + w // 2 + int(30 * math.cos(a)),
                     y + h + 2 + int(30 * math.sin(a))))
    c.fill_poly(dome, (40, 90, 140))
    for sx, sy in ((12, 10), (w - 18, 16), (w // 2, 6)):
        c.circle(x + sx, y + sy, 1, (255, 255, 255))
    cx, cy = x + w // 2, y + h // 2
    c.fill_rect(cx - 30, cy + 6, 60, 6, (120, 120, 126))
    c.fill_rect(cx - 30, cy + 12, 4, 8, (120, 120, 126))
    c.fill_rect(cx + 26, cy + 12, 4, 8, (120, 120, 126))
    c.circle(cx - 6, cy - 12, 6, (240, 240, 240))   # helmet
    c.fill_rect(cx - 12, cy - 6, 12, 14, (240, 240, 240))
    c.line(cx - 12, cy + 2, cx - 20, cy + 8, (240, 240, 240))
    c.line(cx, cy + 2, cx + 8, cy + 8, (240, 240, 240))
    c.line(cx - 10, cy + 8, cx - 16, cy + 6, (200, 200, 200))
    c.line(cx - 2, cy + 8, cx + 4, cy + 6, (200, 200, 200))


SCENE_DRAW = {
    "jet": scene_jet,
    "gavel": scene_gavel,
    "kyiv": scene_kyiv,
    "gaza": scene_gaza,
    "tree": scene_tree,
    "cheetah": scene_cheetah,
    "chess": scene_chess,
    "house": scene_house,
    "leaflets": scene_leaflets,
    "oil": scene_oil,
    "bank": scene_bank,
    "boat": scene_boat,
    "iss": scene_iss,
}


def draw_scenes(c):
    c.text(16, 820, "13 SCENES FROM THE DAY", 1, INK)
    rows = [SCENES[:7], SCENES[7:]]
    pw, ph = 136, 86
    y = 834
    for row in rows:
        total = len(row) * pw + (len(row) - 1) * 8
        x = (W - total) // 2
        for cap1, cap2, kind in row:
            c.fill_rect(x, y, pw, ph, CARD)
            c.rect(x, y, pw, ph, LINE)
            SCENE_DRAW[kind](c, x + 4, y + 4, pw - 8, 56)
            c.text_centered(x + pw // 2, y + 64, cap1, 1, INK)
            c.text_centered(x + pw // 2, y + 73, cap2, 1, MUTED)
            x += pw + 8
        y += ph + 8


# -------------------------------------------------------------- PNG out
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, c):
    raw = bytearray()
    for yy in range(c.h):
        raw.append(0)  # filter: none
        base = yy * c.w * 3
        raw += c.pix[base:base + c.w * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    total = sum(len(r[2]) for r in REGIONS)
    assert total == 47, "expected 47 stories, got %d" % total
    assert len(REGIONS) == 10, "expected 10 regions"
    assert len(CITIES) == 10, "expected 10 map places"
    assert len(SCENES) == 13, "expected 13 scenes"
    fields = set()
    for _, fl, _ in REGIONS:
        fields.update(fl.split())
    assert len(fields) == 15, "expected 15 fields, got %d" % len(fields)

    c = Canvas(W, H, PAPER)
    draw_header(c)
    draw_stories(c)
    draw_map(c)
    draw_timeline(c)
    draw_scenes(c)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, c)
    print("wrote %s (%dx%d, %d bytes)" % (path, W, H, size))


if __name__ == "__main__":
    main()
