#!/usr/bin/env python3
"""World News in One Image - 29 November 2026.

A program that draws a newspaper front page summing up the world news of
Sunday 29 November 2026 and writes it as a 1024x1024 PNG.

Standard library only. No network. Fully deterministic: the same input
always produces the same bytes.

Stories covered (all first reported on 29 November 2026):
  1. Taiwan local elections: KMT wins, nuclear referendum passes 62%.
  2. Strait of Hormuz: tankers hit by mines, Iran-US naval standoff.
  3. Afghanistan: blast at a school in Asadabad kills 10, wounds 110.
  4. Spain: snap general election, far right may enter government.
  5. California: 5.0 earthquake off Manhattan Beach, strongest since 2014.
  6. Also today: Russia-Ukraine energy strikes, Thanksgiving storms cut
     power to 800,000, Black Friday online spend $13.1bn, US Air Force
     Cloud One hacked, Albania anti-government protests.
"""

import math
import os
import struct
import sys
import zlib

WIDTH = 1024
HEIGHT = 1024

# Palette: newsprint front page.
PAPER = (246, 241, 230)
INK = (20, 25, 38)
NAVY = (20, 33, 61)
NAVY_LT = (38, 58, 102)
RED = (193, 39, 45)
RED_LT = (224, 84, 74)
GOLD = (214, 164, 65)
TEAL = (18, 92, 102)
TEAL_DK = (10, 58, 66)
SEA = (23, 68, 92)
SKY = (178, 208, 220)
WHITE = (255, 255, 255)
GREY = (120, 124, 130)
GREY_LT = (205, 205, 198)
ORANGE = (232, 126, 38)
YELLOW = (245, 203, 66)
GREEN = (46, 125, 72)
BROWN = (122, 84, 52)


def _chunk(kind, data):
    """One PNG chunk with its CRC."""
    raw = kind + data
    return struct.pack(">I", len(data)) + raw + struct.pack(">I", zlib.crc32(raw) & 0xFFFFFFFF)


def encode_png(rgb, width, height):
    """Encode a bytes-like RGB buffer as a PNG (filter 0, zlib level 9)."""
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    rows = bytearray()
    stride = width * 3
    for y in range(height):
        rows.append(0)
        rows += rgb[y * stride:(y + 1) * stride]
    body = zlib.compress(bytes(rows), 9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", body)
        + _chunk(b"IEND", b"")
    )


class Canvas:
    """A plain RGB canvas with small raster drawing helpers."""

    def __init__(self, width, height, color):
        self.width = width
        self.height = height
        self.pixels = bytearray(color * (width * height))

    def put(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i] = color[0]
            self.pixels[i + 1] = color[1]
            self.pixels[i + 2] = color[2]

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.width + x0) * 3
            self.pixels[i:i + (x1 - x0) * 3] = row

    def frame(self, x, y, w, h, color, t=2):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.put(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def thick_line(self, x0, y0, x1, y1, color, t=3):
        half = t // 2
        for ox in range(-half, half + 1):
            for oy in range(-half, half + 1):
                self.line(x0 + ox, y0 + oy, x1 + ox, y1 + oy, color)

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dx = int(math.sqrt(max(0, r * r - (yy - cy) * (yy - cy))))
            self.rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def ring(self, cx, cy, r, color, t=2):
        for k in range(t):
            rr = r - k
            if rr <= 0:
                return
            for a in range(360):
                rad = math.radians(a)
                self.put(cx + int(rr * math.cos(rad)), cy + int(rr * math.sin(rad)), color)

    def poly(self, points, color):
        """Scanline fill of a simple polygon."""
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
                    if y1 != y0:
                        xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.rect(int(math.ceil(xs[k])), y, int(math.floor(xs[k + 1])) - int(math.ceil(xs[k])) + 1, 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(cy - ry, cy + ry + 1):
            t = 1.0 - ((yy - cy) / ry) ** 2
            if t < 0:
                continue
            dx = int(rx * math.sqrt(t))
            self.rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def stripe_rows(self, x, y, w, h, colors):
        """Horizontal bands of equal height, one colour each."""
        band = h // len(colors)
        for i, c in enumerate(colors):
            self.rect(x, y + i * band, w, band if i < len(colors) - 1 else h - i * band, c)


# ---------------------------------------------------------------- font

# A small 5x7 bitmap font, one row of five cells per line, '#' = ink.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.#.#", "#..##"),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "*": (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "<": ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    ">": (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, color, align="left"):
    """Draw uppercase text; returns the width in pixels."""
    s = s.upper()
    w = text_width(s, scale)
    if align == "center":
        x -= w // 2
    elif align == "right":
        x -= w
    for ci, ch in enumerate(s):
        glyph = FONT.get(ch, FONT["?"])
        ox = x + ci * 6 * scale
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "#":
                    cv.rect(ox + col * scale, y + row * scale, scale, scale, color)
    return w


def wrap_text(s, max_width, scale):
    """Greedy word wrap into lines that fit max_width pixels."""
    words = s.upper().split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_lines(cv, x, y, lines, scale, color, gap=4, align="left"):
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * (7 * scale + gap), ln, scale, color, align)
    return y + len(lines) * (7 * scale + gap)

# ------------------------------------------------------------ panels

def panel(cv, x, y, w, h, fill=WHITE, border=INK, bw=3):
    cv.rect(x, y, w, h, fill)
    cv.frame(x, y, w, h, border, bw)


def kicker(cv, x, y, label, color=RED):
    """Small red label bar."""
    w = text_width(label, 2) + 16
    cv.rect(x, y, w, 24, color)
    draw_text(cv, x + 8, y + 5, label, 2, WHITE)


def explosion(cv, cx, cy, r, colors):
    """A cartoon blast: jagged star plus circles."""
    pts = []
    for i in range(16):
        ang = math.pi * 2 * i / 16
        rr = r if i % 2 == 0 else int(r * 0.45)
        pts.append((cx + int(rr * math.cos(ang)), cy + int(rr * math.sin(ang))))
    cv.poly(pts, colors[0])
    cv.circle(cx, cy, int(r * 0.55), colors[1])
    cv.circle(cx - int(r * 0.25), cy - int(r * 0.2), int(r * 0.28), colors[2])
    cv.circle(cx + int(r * 0.3), cy + int(r * 0.15), int(r * 0.2), colors[2])


def smoke(cv, x, y, scale=1):
    for dx, dy, r in ((0, 0, 14), (18, -10, 18), (38, -4, 15), (52, -16, 12)):
        cv.circle(x + dx * scale, y + dy * scale, r * scale, GREY)
        cv.circle(x + dx * scale, y + dy * scale, (r - 4) * scale, (168, 168, 162))


def ballot_box(cv, x, y, w, h, body=NAVY, lid=RED):
    """A ballot box with a paper slip going in."""
    cv.rect(x, y + h // 4, w, h - h // 4, body)
    cv.frame(x, y + h // 4, w, h - h // 4, INK, 2)
    cv.rect(x - 4, y + h // 4 - 12, w + 8, 14, lid)
    cv.frame(x - 4, y + h // 4 - 12, w + 8, 14, INK, 2)
    cv.rect(x + w // 2 - 14, y + h // 4 - 9, 28, 5, INK)
    # paper slip
    px = x + w // 2 - 16
    cv.poly([(px, y - 34), (px + 34, y - 34), (px + 30, y + h // 4 - 6), (px - 4, y + h // 4 - 6)], WHITE)
    cv.frame(px, y - 34, 34, 30, INK, 1)
    cv.line(px + 8, y - 22, px + 26, y - 22, INK)
    cv.line(px + 8, y - 12, px + 26, y - 12, INK)
    # big tick on the box front
    cv.thick_line(x + w // 5, y + h // 2 + 6, x + w // 2 - 4, y + h - 22, WHITE, 6)
    cv.thick_line(x + w // 2 - 4, y + h - 22, x + w * 4 // 5, y + h // 2 - 14, WHITE, 6)


def tanker(cv, x, y, w, h):
    """An oil tanker on the sea."""
    cv.rect(x, y + h // 2, w, h // 2, INK)
    cv.rect(x + 6, y + h // 2 - 26, w - 12, 26, (52, 58, 70))
    for i in range(4):
        cx = x + 14 + i * ((w - 28) // 4)
        cv.rect(cx, y + h // 2 - 48, (w - 28) // 4 - 10, 22, (196, 88, 44) if i % 2 else (214, 164, 65))
        cv.frame(cx, y + h // 2 - 48, (w - 28) // 4 - 10, 22, INK, 1)
    cv.rect(x + w - 34, y + h // 2 - 78, 22, 30, WHITE)
    cv.frame(x + w - 34, y + h // 2 - 78, 22, 30, INK, 1)
    cv.rect(x + w - 30, y + h // 2 - 88, 4, 10, RED)
    # waves
    for i in range(5):
        wx = x + 8 + i * ((w - 16) // 5)
        cv.thick_line(wx, y + h - 8, wx + 16, y + h - 16, SKY, 3)
        cv.thick_line(wx + 16, y + h - 16, wx + 32, y + h - 8, SKY, 3)


def schoolhouse(cv, x, y, w, h):
    cv.rect(x, y + h // 3, w, h - h // 3, (222, 190, 140))
    cv.frame(x, y + h // 3, w, h - h // 3, INK, 2)
    cv.poly([(x - 8, y + h // 3 + 2), (x + w // 2, y), (x + w + 8, y + h // 3 + 2)], RED)
    cv.rect(x + w // 2 - 12, y + h - 34, 24, 34, BROWN)
    cv.frame(x + w // 2 - 12, y + h - 34, 24, 34, INK, 2)
    for wx in (x + 12, x + w - 34):
        cv.rect(wx, y + h // 2, 22, 20, SKY)
        cv.frame(wx, y + h // 2, 22, 20, INK, 2)


def seismograph(cv, x, y, w, h, color=RED):
    pts = []
    n = 24
    for i in range(n + 1):
        px = x + i * w // n
        if i % 4 == 0:
            py = y + h // 2
        elif i % 4 == 1:
            py = y + 6
        elif i % 4 == 2:
            py = y + h - 6
        else:
            py = y + h // 3
        pts.append((px, py))
    for i in range(len(pts) - 1):
        cv.thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], color, 3)


def crack(cv, x, y, w, h, color=INK):
    pts = [(x, y)]
    steps = 7
    for i in range(1, steps + 1):
        px = x + i * w // steps
        py = y + (h // 2 if i % 2 else 4)
        pts.append((px, py))
    for i in range(len(pts) - 1):
        cv.thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], color, 4)


# ------------------------------------------------------------ the page

def draw_page(cv):
    cv.rect(0, 0, WIDTH, HEIGHT, PAPER)

    # ---- masthead
    cv.rect(0, 0, WIDTH, 118, NAVY)
    cv.rect(0, 118, WIDTH, 6, RED)
    draw_text(cv, 32, 22, "THE WORLD IN ONE IMAGE", 6, WHITE)
    draw_text(cv, 32, 82, "SUNDAY 29 NOVEMBER 2026", 3, GOLD)
    draw_text(cv, WIDTH - 32, 82, "SIX STORIES, ONE DAY", 3, WHITE, align="right")

    # ---- feature: Taiwan (left, big)
    fx, fy, fw, fh = 24, 140, 596, 330
    panel(cv, fx, fy, fw, fh)
    cv.rect(fx, fy, fw, 132, TEAL)
    cv.rect(fx, fy + 132, fw, 4, GOLD)
    kicker(cv, fx + 14, fy + 14, "LEAD STORY")
    draw_text(cv, fx + 14, fy + 46, "TAIWAN VOTES", 6, WHITE)
    draw_text(cv, fx + 14, fy + 92, "KMT WINS LOCAL POLLS", 3, WHITE)
    ballot_box(cv, fx + fw - 120, fy + 196, 110, 100)
    draw_text(cv, fx + 14, fy + 158, "VOTERS BACK NUCLEAR", 4, INK)
    draw_text(cv, fx + 14, fy + 196, "POWER IN REFERENDUM", 4, INK)
    draw_text(cv, fx + 14, fy + 234, "62% SAY YES", 5, RED)
    lines = wrap_text("Opposition KMT takes 10 of 22 races in its best local result in a decade; the DPP loses ground.", fw - 200, 2)
    draw_lines(cv, fx + 14, fy + 276, lines, 2, INK, gap=3)

    # ---- Hormuz (right, top)
    hx, hy, hw, hh = 644, 140, 356, 330
    panel(cv, hx, hy, hw, hh)
    cv.rect(hx, hy, hw, 150, SEA)
    cv.rect(hx, hy + 150, hw, 4, ORANGE)
    kicker(cv, hx + 12, hy + 12, "GULF CRISIS")
    draw_text(cv, hx + 12, hy + 44, "HORMUZ IN", 5, WHITE)
    draw_text(cv, hx + 12, hy + 82, "FLAMES", 5, WHITE)
    draw_text(cv, hx + 12, hy + 120, "TANKERS HIT BY MINES", 2, GOLD)
    tanker(cv, hx + 18, hy + 176, hw - 36, 84)
    explosion(cv, hx + hw - 66, hy + 178, 26, (ORANGE, YELLOW, WHITE))
    smoke(cv, hx + hw - 96, hy + 168)
    draw_text(cv, hx + 12, hy + 276, "IRAN VOWS TO BREAK", 3, INK)
    draw_text(cv, hx + 12, hy + 300, "US BLOCKADE", 3, INK)

    # ---- row two: three panels
    ry, rh = 494, 246
    # Afghanistan
    ax, aw = 24, 316
    panel(cv, ax, ry, aw, rh)
    kicker(cv, ax + 10, ry + 10, "AFGHANISTAN")
    draw_text(cv, ax + 10, ry + 44, "SCHOOL BLAST", 4, INK)
    draw_text(cv, ax + 10, ry + 76, "KILLS 10", 4, RED)
    schoolhouse(cv, ax + 46, ry + 108, 150, 84)
    explosion(cv, ax + aw - 48, ry + 118, 20, (ORANGE, YELLOW, WHITE))
    lines = wrap_text("Blast by a school in Asadabad: 10 killed, 110 hurt, mostly children.", aw - 20, 2)
    draw_lines(cv, ax + 10, ry + 196, lines, 2, INK, gap=2)

    # Spain
    sx, sw = 356, 316
    panel(cv, sx, ry, sw, rh)
    kicker(cv, sx + 10, ry + 10, "SPAIN")
    draw_text(cv, sx + 10, ry + 44, "SPAIN VOTES", 4, INK)
    draw_text(cv, sx + 10, ry + 76, "TODAY", 4, RED)
    cv.stripe_rows(sx + 30, ry + 112, sw - 60, 54, (RED, YELLOW, RED))
    cv.frame(sx + 30, ry + 112, sw - 60, 54, INK, 2)
    lines = wrap_text("Snap election: far right may enter government, a first since Franco.", sw - 20, 2)
    draw_lines(cv, sx + 10, ry + 184, lines, 2, INK, gap=2)

    # California quake
    qx, qw = 688, 312
    panel(cv, qx, ry, qw, rh)
    kicker(cv, qx + 10, ry + 10, "CALIFORNIA")
    draw_text(cv, qx + 10, ry + 44, "QUAKE 5.0", 4, INK)
    draw_text(cv, qx + 10, ry + 76, "SHAKES L.A.", 4, RED)
    cv.rect(qx + 10, ry + 108, qw - 20, 56, (232, 228, 216))
    cv.frame(qx + 10, ry + 108, qw - 20, 56, INK, 2)
    seismograph(cv, qx + 20, ry + 114, qw - 40, 44)
    crack(cv, qx + 20, ry + 172, qw - 40, 22)
    lines = wrap_text("Strongest since 2014; 40 aftershocks, windows shattered at LAX.", qw - 20, 2)
    draw_lines(cv, qx + 10, ry + 196, lines, 2, INK, gap=2)

    # ---- also today ticker
    tx, ty, tw, th = 24, 764, 976, 158
    cv.rect(tx, ty, tw, th, NAVY)
    cv.frame(tx, ty, tw, th, INK, 3)
    draw_text(cv, tx + 16, ty + 14, "ALSO TODAY", 3, GOLD)
    items = [
        ("UKRAINE", "Russia strikes energy grid; 10 killed in Nizhyn drone attack.", RED_LT),
        ("USA", "Thanksgiving storms cut power to 800,000; Black Friday $13.1bn online.", GOLD),
        ("CYBER", "Hackers breach US Air Force Cloud One platform.", ORANGE),
        ("ALBANIA", "Police clash with thousands of protesters in Tirana.", (150, 190, 220)),
    ]
    yy = ty + 46
    for tag, text, dot in items:
        cv.circle(tx + 26, yy + 7, 6, dot)
        draw_text(cv, tx + 42, yy, tag, 2, GOLD)
        draw_text(cv, tx + 42 + text_width(tag + "  ", 2), yy, text, 2, WHITE)
        yy += 26

    # ---- footer
    cv.rect(0, 946, WIDTH, 78, NAVY)
    cv.rect(0, 946, WIDTH, 4, RED)
    draw_text(cv, 32, 966, "29 NOVEMBER 2026", 4, WHITE)
    draw_text(cv, 32, 994, "TAIWAN - HORMUZ - AFGHANISTAN - SPAIN - L.A.", 2, GOLD)
    draw_text(cv, WIDTH - 32, 966, "THE WORLD, IN ONE IMAGE", 3, WHITE, align="right")
    draw_text(cv, WIDTH - 32, 994, "DRAWN FROM THE DAY'S REPORTS", 2, GREY_LT, align="right")


def main():
    cv = Canvas(WIDTH, HEIGHT, PAPER)
    draw_page(cv)
    data = encode_png(bytes(cv.pixels), WIDTH, HEIGHT)
    out = "/output/entry.png"
    if not os.path.isdir("/output"):
        out = "entry.png"
    with open(out, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (out, len(data)))


if __name__ == "__main__":
    sys.exit(main())
