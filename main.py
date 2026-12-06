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
    if x < 0 or x >= W or y < 0 or y >= H:
        return
    o = (y * W + x) * 3
    pix[o:o + 3] = bytes(c)


def fill_rect(x0, y0, x1, y1, c):
    lo_x = x0 if x0 > 0 else 0
    lo_y = y0 if y0 > 0 else 0
    hi_x = x1 if x1 < W else W
    hi_y = y1 if y1 < H else H
    span = hi_x - lo_x
    if span <= 0 or hi_y <= lo_y:
        return
    band = bytes(c) * span
    for yy in range(lo_y, hi_y):
        o = (yy * W + lo_x) * 3
        pix[o:o + 3 * span] = band


def hline(x0, x1, y, c, t=1):
    fill_rect(x0, y, x1, y + t, c)


def line(x0, y0, x1, y1, c, t=1):
    run = abs(x1 - x0)
    rise = -abs(y1 - y0)
    step_x = 1 if x0 < x1 else -1
    step_y = 1 if y0 < y1 else -1
    bal = run + rise
    half = t // 2
    while True:
        fill_rect(x0 - half, y0 - half, x0 - half + t, y0 - half + t, c)
        if x0 == x1 and y0 == y1:
            break
        bal2 = 2 * bal
        if bal2 >= rise:
            bal += rise
            x0 += step_x
        if bal2 <= run:
            bal += run
            y0 += step_y


def fill_circle(cx, cy, r, c):
    rr = r * r
    for yy in range(cy - r, cy + r + 1):
        off = yy - cy
        half = int((rr - off * off) ** 0.5)
        fill_rect(cx - half, yy, cx + half + 1, yy + 1, c)


def fill_ellipse(cx, cy, rx, ry, c):
    for yy in range(cy - ry, cy + ry + 1):
        frac = (yy - cy) / ry
        rem = 1.0 - frac * frac
        if rem < 0:
            continue
        half = int(rx * (rem ** 0.5))
        fill_rect(cx - half, yy, cx + half + 1, yy + 1, c)


def fill_poly(pts, c):
    all_y = [p[1] for p in pts]
    top = max(min(all_y), 0)
    bot = min(max(all_y), H - 1)
    n = len(pts)
    for yy in range(top, bot + 1):
        hits = []
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if (ay <= yy < by) or (by <= yy < ay):
                f = (yy - ay) / (by - ay)
                hits.append(ax + f * (bx - ax))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            fill_rect(int(hits[i]), yy, int(hits[i + 1]) + 1, yy + 1, c)


def lerp(a, b, t):
    out = []
    for k in range(3):
        out.append(int(a[k] + (b[k] - a[k]) * t))
    return tuple(out)


def vgrad(y0, y1, stops):
    """Vertical gradient through (y, color) stops."""
    for yy in range(y0, y1):
        for i in range(len(stops) - 1):
            (ya, ca), (yb, cb) = stops[i], stops[i + 1]
            if ya <= yy <= yb:
                f = 0.0 if yb == ya else (yy - ya) / (yb - ya)
                fill_rect(0, yy, W, yy + 1, lerp(ca, cb, f))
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
    gap = scale // 2 or 1
    return 5 * scale + gap


def text_w(s, scale):
    if not s:
        return 0
    step = _adv(scale)
    return len(s) * step - (scale // 2 or 1)


def draw_text(x, y, s, scale, c):
    step = _adv(scale)
    for ch in s:
        glyph = FONT.get(ch)
        if glyph:
            for ri in range(7):
                bits = glyph[ri]
                for ci in range(5):
                    if bits[ci] == "#":
                        fill_rect(x + ci * scale, y + ri * scale,
                                  x + ci * scale + scale,
                                  y + ri * scale + scale, c)
        x += step


def draw_text_center(cx, y, s, scale, c):
    draw_text(cx - text_w(s, scale) // 2, y, s, scale, c)


def wrap(s, max_chars):
    out, cur = [], ""
    for w in s.split(" "):
        trial = (cur + " " + w) if cur else w
        if len(trial) <= max_chars:
            cur = trial
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out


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
    day = "SUNDAY 6 DECEMBER 2026"
    draw_text_center(512, 42, day, 6, WHITE)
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
        (170, 205, 115, 19, (90, 44, 84)),
        (350, 175, 85, 14, (120, 58, 88)),
        (630, 215, 95, 17, (200, 110, 90)),
        (910, 255, 75, 13, (230, 140, 90)),
        (110, 305, 75, 12, (90, 44, 84)),
        (950, 365, 65, 11, (200, 110, 90)),
    ]:
        fill_ellipse(cx, cy, rx, ry, c)
    # distant cliffs, far left
    fill_poly([(0, 470), (0, 380), (60, 350), (120, 390),
               (180, 360), (210, 470)], CLIFF)
    # birds crossing the dawn
    for (bx, by, s) in [(300, 250, 9), (340, 238, 7), (620, 245, 8)]:
        line(bx - s, by, bx, by - 5, (40, 26, 48), 2)
        line(bx, by - 5, bx + s, by, (40, 26, 48), 2)
    # distant tanker on the horizon
    fill_rect(880, 448, 990, 470, (30, 22, 44))
    fill_rect(920, 436, 950, 448, (30, 22, 44))


def draw_smoke():
    # smoke trail curling up and back from the falling jet
    trail = [(654, 218, 26), (698, 200, 32), (742, 180, 38),
             (788, 162, 44), (834, 146, 48), (878, 132, 52),
             (918, 120, 54), (954, 110, 54)]
    for (sx, sy, sr) in trail:
        fill_circle(sx, sy, sr, SMOKE)
    for (sx, sy, sr) in [(706, 196, 20), (796, 158, 26), (886, 128, 30)]:
        fill_circle(sx, sy, sr, SMOKE_LIGHT)


def draw_jet():
    # F-16 nose-down, banking toward the sea at lower left
    # tail fin
    fill_poly([(642, 226), (670, 154), (688, 162), (666, 232)], JET_DARK)
    # swept wing, upper side
    fill_poly([(606, 254), (706, 194), (722, 210), (622, 286)], JET_DARK)
    # swept wing, lower side
    fill_poly([(566, 304), (476, 384), (492, 400), (592, 334)], JET_DARK)
    # fuselage: tail at upper right, nose diving to lower left
    fill_poly([(646, 212), (670, 236), (566, 334), (476, 406),
               (458, 392), (546, 316), (624, 230)], JET)
    # nose tip
    fill_poly([(476, 406), (458, 392), (444, 402), (458, 418)], JET_DARK)
    # canopy
    fill_ellipse(526, 334, 16, 26, CANOPY)
    fill_ellipse(520, 326, 6, 12, (140, 200, 230))
    # panel lines
    line(636, 220, 486, 396, JET_LINE, 2)
    # fire glow at the tail
    fill_circle(658, 220, 14, (255, 140, 40))
    fill_circle(658, 220, 8, (255, 220, 120))


def draw_sea():
    fill_rect(0, 470, W, 630, SEA)
    fill_rect(0, 470, W, 478, (16, 84, 104))
    # wave crests, deterministic
    for yy in range(484, 628, 16):
        x = (yy * 5) % 80
        while x < W:
            w = 30 + ((yy + x) % 4) * 10
            fill_rect(x, yy, x + w, yy + 3, WAVE)
            x += 90
    # dark troughs
    for yy in range(498, 628, 24):
        x = (yy * 13) % 60 + 20
        while x < W:
            fill_rect(x, yy, x + 40, yy + 4, SEA_DARK)
            x += 120


def draw_rescue():
    # life raft with the pilot, left of centre
    fill_ellipse(600, 596, 46, 16, RAFT)
    fill_ellipse(600, 590, 40, 12, (255, 150, 70))
    fill_circle(600, 576, 7, (245, 220, 200))
    fill_poly([(592, 582), (608, 582), (612, 596), (588, 596)], (40, 60, 90))
    # pilot's raised arm
    line(604, 584, 616, 566, (245, 220, 200), 3)
    # rescue swimmer in the water beside the raft
    fill_circle(556, 604, 5, (245, 220, 200))
    fill_rect(550, 606, 562, 614, (40, 60, 90))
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
    line(694, 612, 648, 622, WAVE, 2)


def draw_headline():
    fill_rect(0, 630, W, 690, NAVY)
    hline(0, W, 630, GOLD, 3)
    lead = "F-16 DOWN NEAR HORMUZ"
    draw_text_center(512, 638, lead, 3, WHITE)
    sub = "PILOT RESCUED BY DRONE BOAT"
    draw_text_center(512, 666, sub, 2, GOLD)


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
    label = "ALL REPORTED 6 DECEMBER 2026"
    draw_text(W - 24 - text_w(label, 2), 706, label, 2, WHITE)
    hline(0, W, 736, NAVY_LINE, 2)
    row_tops = [744, 836, 928]
    for yy in (836, 928):
        hline(0, W, yy, NAVY_LINE, 2)
    for x in (256, 512, 768):
        fill_rect(x, 744, x + 2, 1016, NAVY_LINE)
    for i, item in enumerate(TICKERS):
        col = i % 4
        row = i // 4
        cx = col * 256
        centre = row_tops[row] + 44
        wrapped = wrap(item, 19)
        block_h = len(wrapped) * 18
        ty = centre - block_h // 2 + 2
        fill_rect(cx + 16, centre - 5, cx + 26, centre + 5, BULLETS[i % 4])
        for ln in wrapped:
            draw_text(cx + 34, ty, ln, 2, WHITE)
            ty += 18


# ------------------------------------------------------------------------ png
def png_bytes():
    raw = bytearray()
    stride = W * 3
    for yy in range(H):
        raw.append(0)
        raw += pix[yy * stride:(yy + 1) * stride]

    def chunk(kind, data):
        size = struct.pack(">I", len(data))
        body = size + kind + data
        crc = struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return body + crc

    header = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    sig = b"\x89PNG\r\n\x1a\n"
    return (sig
            + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw_masthead()
    draw_hero()
    draw_ticker()
    dest = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(dest, exist_ok=True)
    path = os.path.join(dest, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes())


if __name__ == "__main__":
    main()
