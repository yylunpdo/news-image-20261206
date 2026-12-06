#!/usr/bin/env python3
"""news-image-20261206: one image summing up the world's news of
Sunday 6 December 2026.

Pure Python 3.13 standard library. Draws a 1024x1024 editorial
front page with a manual rasterizer and a manual PNG encoder
(no Pillow, no network, no randomness, no clock): the same bytes
every run.

Layout:
  masthead  "SUNDAY 6 DECEMBER 2026"
  hero      an F-16 going down at dawn near the Strait of Hormuz,
            a drone boat racing to the pilot's life raft
  ticker    12 stories from 6 December 2026, 3 rows x 4 columns
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- canvas
pix = bytearray(W * H * 3)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        pix[i] = c[0]
        pix[i + 1] = c[1]
        pix[i + 2] = c[2]


def fill_rect(x0, y0, x1, y1, c):
    x0 = max(x0, 0)
    y0 = max(y0, 0)
    x1 = min(x1, W)
    y1 = min(y1, H)
    if x0 >= x1 or y0 >= y1:
        return
    row = bytes(c) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        pix[i:i + 3 * (x1 - x0)] = row


def hline(x0, x1, y, c, t=1):
    fill_rect(x0, y, x1, y + t, c)


def line(x0, y0, x1, y1, c, t=1):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        fill_rect(x0 - t // 2, y0 - t // 2, x0 - t // 2 + t, y0 - t // 2 + t, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def fill_circle(cx, cy, r, c):
    r2 = r * r
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        dx = int((r2 - dy * dy) ** 0.5)
        fill_rect(cx - dx, y, cx + dx + 1, y + 1, c)


def fill_ellipse(cx, cy, rx, ry, c):
    for y in range(cy - ry, cy + ry + 1):
        dy = (y - cy) / ry
        rem = 1.0 - dy * dy
        if rem < 0:
            continue
        dx = int(rx * (rem ** 0.5))
        fill_rect(cx - dx, y, cx + dx + 1, y + 1, c)


def fill_poly(pts, c):
    ys = [p[1] for p in pts]
    y0 = max(min(ys), 0)
    y1 = min(max(ys), H - 1)
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if (ay <= y < by) or (by <= y < ay):
                t = (y - ay) / (by - ay)
                xs.append(ax + t * (bx - ax))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_rect(int(xs[i]), y, int(xs[i + 1]) + 1, y + 1, c)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(y0, y1, stops):
    """Vertical gradient through (y, color) stops."""
    for y in range(y0, y1):
        for i in range(len(stops) - 1):
            (ya, ca), (yb, cb) = stops[i], stops[i + 1]
            if ya <= y <= yb:
                t = 0.0 if yb == ya else (y - ya) / (yb - ya)
                fill_rect(0, y, W, y + 1, lerp(ca, cb, t))
                break


# ------------------------------------------------------------------- font
# 5x7 bitmap font, uppercase + digits + the punctuation the page needs.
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
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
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
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "'": ("..#..", "..#..", "..#..", ".....", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "&": (".###.", "#...#", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
}


def _adv(scale):
    return 5 * scale + max(1, scale // 2)


def text_w(s, scale):
    if not s:
        return 0
    return len(s) * _adv(scale) - max(1, scale // 2)


def draw_text(x, y, s, scale, c):
    adv = _adv(scale)
    for ch in s:
        g = FONT.get(ch)
        if g:
            for r in range(7):
                row = g[r]
                for col in range(5):
                    if row[col] == "#":
                        fill_rect(x + col * scale, y + r * scale,
                                  x + col * scale + scale,
                                  y + r * scale + scale, c)
        x += adv


def draw_text_center(cx, y, s, scale, c):
    draw_text(cx - text_w(s, scale) // 2, y, s, scale, c)


def wrap(s, max_chars):
    lines, cur = [], ""
    for w in s.split(" "):
        t = (cur + " " + w) if cur else w
        if len(t) <= max_chars:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ palette
NAVY = (11, 31, 58)
NAVY_LINE = (30, 58, 92)
GOLD = (232, 178, 84)
WHITE = (245, 244, 238)
SOFT = (160, 190, 220)
JET = (205, 214, 224)
JET_DARK = (150, 166, 180)
JET_LINE = (110, 124, 138)
CANOPY = (18, 48, 74)
SMOKE = (120, 116, 118)
SMOKE_LIGHT = (170, 164, 160)
SEA = (10, 58, 78)
SEA_DARK = (7, 38, 54)
WAVE = (190, 225, 230)
RAFT = (255, 120, 40)
BOAT = (190, 198, 206)
BOAT_DARK = (120, 130, 140)
CLIFF = (52, 34, 56)

BULLETS = [(255, 126, 61), (24, 164, 184), (232, 178, 84), (255, 120, 140)]

TICKERS = [
    "F-16 DOWN NEAR HORMUZ",
    "HASAN EXECUTED BY FIRING SQUAD",
    "CHINA TUNNEL FIRE KILLS 26",
    "HOUTHIS THREATEN RIYADH",
    "PAKISTAN MINE ATTACK: 8 DEAD",
    "MI6: 600K RUSSIAN TROOPS KILLED",
    "WALTZ IS PRESS SECRETARY",
    "CUBA LEAFLET PLANE ROW",
    "CHINA SPACE MISSILE TEST",
    "AI CRYPTO FLAWS FOUND",
    "BITCOIN BELOW $41K",
    "GAZA CAMPS FLOODED",
]


# ------------------------------------------------------------------ masthead
def draw_masthead():
    fill_rect(0, 0, W, 118, NAVY)
    hline(0, W, 4, GOLD, 3)
    draw_text_center(512, 16, "THE WORLD IN ONE PICTURE", 2, GOLD)
    draw_text_center(512, 42, "SUNDAY 6 DECEMBER 2026", 6, WHITE)
    draw_text_center(512, 94, "TWELVE STORIES FROM AROUND THE WORLD", 2, SOFT)
    hline(0, W, 114, GOLD, 4)


# ---------------------------------------------------------------------- hero
def draw_dawn():
    vgrad(118, 470, [
        (118, (38, 24, 64)),
        (220, (120, 50, 80)),
        (320, (230, 110, 60)),
        (400, (255, 170, 80)),
        (470, (255, 196, 110)),
    ])
    # low sun, right side
    fill_circle(790, 330, 92, (247, 160, 80))
    fill_circle(790, 330, 72, (255, 190, 90))
    fill_circle(790, 330, 52, (255, 233, 168))
    # thin dawn clouds
    for (cx, cy, rx, ry, c) in [
        (180, 200, 120, 20, (90, 44, 84)),
        (360, 170, 90, 15, (120, 58, 88)),
        (640, 210, 100, 18, (200, 110, 90)),
        (920, 250, 80, 14, (230, 140, 90)),
        (120, 300, 80, 13, (90, 44, 84)),
        (960, 360, 70, 12, (200, 110, 90)),
    ]:
        fill_ellipse(cx, cy, rx, ry, c)
    # distant cliffs, far left
    fill_poly([(0, 470), (0, 380), (60, 350), (120, 390),
               (180, 360), (210, 470)], CLIFF)


def draw_smoke():
    # smoke trail curling up and back from the falling jet
    trail = [(648, 214, 26), (692, 196, 32), (736, 176, 38),
             (782, 158, 44), (828, 142, 48), (872, 128, 52),
             (912, 116, 54), (948, 106, 54)]
    for (sx, sy, sr) in trail:
        fill_circle(sx, sy, sr, SMOKE)
    for (sx, sy, sr) in [(700, 192, 20), (790, 154, 26), (880, 124, 30)]:
        fill_circle(sx, sy, sr, SMOKE_LIGHT)


def draw_jet():
    # F-16 nose-down, banking toward the sea at lower left
    # tail fin
    fill_poly([(636, 222), (664, 150), (682, 158), (660, 228)], JET_DARK)
    # swept wing, upper side
    fill_poly([(600, 250), (700, 190), (716, 206), (616, 282)], JET_DARK)
    # swept wing, lower side
    fill_poly([(560, 300), (470, 380), (486, 396), (586, 330)], JET_DARK)
    # fuselage: tail at upper right, nose diving to lower left
    fill_poly([(640, 208), (664, 232), (560, 330), (470, 402),
               (452, 388), (540, 312), (618, 226)], JET)
    # nose tip
    fill_poly([(470, 402), (452, 388), (438, 398), (452, 414)], JET_DARK)
    # canopy
    fill_ellipse(520, 330, 16, 26, CANOPY)
    fill_ellipse(514, 322, 6, 12, (140, 200, 230))
    # panel lines
    line(630, 216, 480, 392, JET_LINE, 2)
    # fire glow at the tail
    fill_circle(652, 216, 14, (255, 140, 40))
    fill_circle(652, 216, 8, (255, 220, 120))


def draw_sea():
    fill_rect(0, 470, W, 630, SEA)
    fill_rect(0, 470, W, 478, (16, 84, 104))
    # wave crests, deterministic
    for y in range(486, 626, 18):
        x = (y * 7) % 90
        while x < W:
            w = 34 + ((y + x) % 3) * 12
            fill_rect(x, y, x + w, y + 3, WAVE)
            x += 96
    # dark troughs
    for y in range(500, 626, 26):
        x = (y * 11) % 70 + 30
        while x < W:
            fill_rect(x, y, x + 44, y + 4, SEA_DARK)
            x += 130


def draw_rescue():
    # life raft with the pilot, left of centre
    fill_ellipse(600, 596, 46, 16, RAFT)
    fill_ellipse(600, 590, 40, 12, (255, 150, 70))
    fill_circle(600, 576, 7, (245, 220, 200))
    fill_poly([(592, 582), (608, 582), (612, 596), (588, 596)], (40, 60, 90))
    # pilot's raised arm
    line(604, 584, 616, 566, (245, 220, 200), 3)
    # drone boat racing in from the right
    fill_poly([(700, 586), (800, 586), (812, 606), (694, 606)], BOAT)
    fill_poly([(700, 586), (800, 586), (796, 576), (706, 576)], BOAT_DARK)
    fill_rect(706, 586, 794, 592, (255, 120, 40))
    # mast + antenna + sensor dome
    line(748, 576, 748, 548, BOAT_DARK, 3)
    fill_circle(748, 546, 5, BOAT_DARK)
    fill_circle(772, 572, 7, (245, 244, 238))
    # wake trailing behind the boat
    line(694, 600, 640, 612, WAVE, 3)
    line(694, 606, 636, 620, WAVE, 2)
    line(700, 594, 660, 600, WAVE, 2)


def draw_headline():
    fill_rect(0, 630, W, 690, NAVY)
    hline(0, W, 630, GOLD, 3)
    draw_text_center(512, 638, "F-16 DOWN NEAR HORMUZ", 3, WHITE)
    draw_text_center(512, 666, "PILOT RESCUED BY DRONE BOAT", 2, GOLD)


def draw_hero():
    draw_dawn()
    draw_smoke()
    draw_jet()
    draw_sea()
    draw_rescue()
    draw_headline()


# --------------------------------------------------------------------- ticker
def draw_ticker():
    fill_rect(0, 690, W, H, NAVY)
    hline(0, W, 690, GOLD, 4)
    draw_text(24, 706, "THE DAY IN BRIEF", 2, GOLD)
    right = "ALL REPORTED 6 DECEMBER 2026"
    draw_text(W - 24 - text_w(right, 2), 706, right, 2, WHITE)
    hline(0, W, 736, NAVY_LINE, 2)
    rows = [744, 836, 928]
    for y in (836, 928):
        hline(0, W, y, NAVY_LINE, 2)
    for x in (256, 512, 768):
        fill_rect(x, 744, x + 2, 1016, NAVY_LINE)
    for i, item in enumerate(TICKERS):
        col = i % 4
        row = i // 4
        cell_x = col * 256
        mid = rows[row] + 44
        lines = wrap(item, 19)
        total = len(lines) * 18
        y = mid - total // 2 + 2
        fill_rect(cell_x + 16, mid - 5, cell_x + 26, mid + 5, BULLETS[i % 4])
        for ln in lines:
            draw_text(cell_x + 34, y, ln, 2, WHITE)
            y += 18


# ------------------------------------------------------------------------ png
def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pix[y * stride:(y + 1) * stride]

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw_masthead()
    draw_hero()
    draw_ticker()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png_bytes())


if __name__ == "__main__":
    main()
