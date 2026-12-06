"""Deterministic generator for the 5 December 2026 world-news image.

Standard library only. Draws on a 2x canvas, box-filters it down to
1024x1024 and writes entry.png with zlib + struct. No clock, no randomness.
"""
import os
import struct
import zlib

W = H = 1024          # output size
SS = 2                # supersampling factor
CW, CH = W * SS, H * SS

# ---------------------------------------------------------------- font 5x7
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", "##...", "##..."],
    ",": [".....", ".....", ".....", ".....", "##...", ".#...", "#...."],
    ":": [".....", "##...", "##...", ".....", "##...", "##...", "....."],
    ";": [".....", "##...", "##...", ".....", "##...", ".#...", "#...."],
    "'": ["#....", "#....", "#....", ".....", ".....", ".....", "....."],
    "-": [".....", ".....", ".....", ".###.", ".....", ".....", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "(": [".#...", "#....", "#....", "#....", "#....", "#....", ".#..."],
    ")": ["#....", ".#...", ".#...", ".#...", ".#...", ".#...", "#...."],
    "*": [".....", ".....", ".###.", ".###.", ".###.", ".....", "....."],
}
NARROW = {".": 2, ",": 2, ":": 2, ";": 2, "'": 1, "(": 2, ")": 2, " ": 3}


def glyph_width(ch):
    return NARROW.get(ch, 5)


def text_width(s, scale):
    if not s:
        return 0
    return sum((glyph_width(c) + 1) * scale for c in s) - scale


# ---------------------------------------------------------------- canvas
buf = bytearray(CW * CH * 3)


def hexc(h):
    h = h.lstrip("#")
    return bytes((int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)))


def span(y, x0, x1, col):
    """Fill canvas pixels [x0, x1) on row y (canvas coords)."""
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW, x1)
    if x1 <= x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0) * 3] = col * (x1 - x0)


def rect(x, y, w, h, col):
    """Rectangle in 1x coordinates (floats allowed)."""
    x0, y0 = round(x * SS), round(y * SS)
    x1, y1 = round((x + w) * SS), round((y + h) * SS)
    for yy in range(y0, y1):
        span(yy, x0, x1, col)


def circle(cx, cy, r, col):
    cx, cy, r = cx * SS, cy * SS, r * SS
    for yy in range(int(cy - r) - 1, int(cy + r) + 2):
        dy = yy + 0.5 - cy
        d = r * r - dy * dy
        if d <= 0:
            continue
        dx = d ** 0.5
        span(yy, round(cx - dx), round(cx + dx), col)


def polygon(pts, col):
    """Even-odd scanline fill, 1x coordinates."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    n = len(p)
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        sy = yy + 0.5
        xs = []
        for i in range(n):
            x0, y0 = p[i]
            x1, y1 = p[(i + 1) % n]
            if (y0 <= sy < y1) or (y1 <= sy < y0):
                xs.append(x0 + (sy - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            span(yy, round(xs[k]), round(xs[k + 1]), col)


def line(x0, y0, x1, y1, w, col):
    dx, dy = x1 - x0, y1 - y0
    ln = (dx * dx + dy * dy) ** 0.5 or 1.0
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
             (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], col)


def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col)


def text(s, x, y, scale, col):
    """Draw text with top-left at (x, y) in 1x coords; scale in 1x px."""
    u = scale * SS
    cx = x * SS
    for ch in s:
        g = FONT.get(ch, FONT[" "])
        gw = glyph_width(ch)
        for r, row in enumerate(g):
            c = 0
            while c < gw:
                if row[c] == "#":
                    c2 = c
                    while c2 < gw and row[c2] == "#":
                        c2 += 1
                    y0 = round(y * SS + r * u)
                    y1 = round(y * SS + (r + 1) * u)
                    for yy in range(y0, y1):
                        span(yy, round(cx + c * u), round(cx + c2 * u), col)
                    c = c2
                else:
                    c += 1
        cx += (gw + 1) * u


def text_center(s, cx, y, scale, col):
    text(s, cx - text_width(s, scale) / 2, y, scale, col)


def wrap(s, scale, maxw):
    words, lines, cur = s.split(" "), [], ""
    for wd in words:
        t = wd if not cur else cur + " " + wd
        if text_width(t, scale) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- palette
BG = hexc("#0f1b2d")
CARD = hexc("#f6f1e7")
INK = hexc("#1b2330")
GREY = hexc("#8a93a3")
WHITE = hexc("#ffffff")
AMBER = hexc("#f2b233")
FLAME = hexc("#f26a21")
FLAME2 = hexc("#ffd23f")
SMOKE = hexc("#6b7280")
DARK = hexc("#2b2f36")
SEA = hexc("#2f6fa3")


# ---------------------------------------------------------------- icons
def icon_tanker(cx, cy):
    rect(cx - 50, cy + 22, 100, 14, SEA)
    polygon([(cx - 46, cy + 4), (cx + 50, cy + 4), (cx + 38, cy + 26),
             (cx - 40, cy + 26)], hexc("#8c2f25"))
    rect(cx + 18, cy - 12, 22, 16, DARK)
    rect(cx + 24, cy - 24, 6, 12, DARK)
    for fx in (-30, -8):
        polygon([(cx + fx - 10, cy + 4), (cx + fx, cy - 26),
                 (cx + fx + 10, cy + 4)], FLAME)
        polygon([(cx + fx - 5, cy + 4), (cx + fx, cy - 12),
                 (cx + fx + 5, cy + 4)], FLAME2)
    circle(cx - 22, cy - 38, 9, SMOKE)
    circle(cx - 10, cy - 44, 7, SMOKE)


def icon_forum(cx, cy):
    rrect(cx - 46, cy - 46, 62, 34, 8, WHITE)
    polygon([(cx - 30, cy - 13), (cx - 22, cy - 13), (cx - 34, cy - 2)], WHITE)
    for i in range(3):
        circle(cx - 31 + i * 15, cy - 29, 4, hexc("#3a6ea5"))
    polygon([(cx - 6, cy + 4), (cx + 40, cy + 4), (cx + 34, cy + 44),
             (cx, cy + 44)], hexc("#5b3a29"))
    rect(cx - 10, cy, 54, 7, hexc("#7a5238"))
    line(cx + 17, cy, cx + 30, cy - 22, 3, DARK)
    circle(cx + 31, cy - 25, 6, DARK)


def icon_tunnel(cx, cy):
    rect(cx - 50, cy - 8, 100, 50, hexc("#7c8796"))
    circle(cx, cy - 8, 50, hexc("#7c8796"))
    circle(cx, cy, 38, hexc("#171a1f"))
    rect(cx - 38, cy, 76, 42, hexc("#171a1f"))
    rect(cx - 50, cy + 34, 100, 8, hexc("#3b3f46"))
    rect(cx - 30, cy + 10, 34, 22, hexc("#c9ced6"))
    rect(cx + 4, cy + 16, 16, 16, hexc("#c9ced6"))
    for fx in (-22, -6, 10):
        polygon([(cx + fx - 9, cy + 12), (cx + fx, cy - 22),
                 (cx + fx + 9, cy + 12)], FLAME)
        polygon([(cx + fx - 4, cy + 12), (cx + fx, cy - 6),
                 (cx + fx + 4, cy + 12)], FLAME2)


def icon_mine(cx, cy):
    polygon([(cx - 52, cy + 40), (cx - 6, cy - 34), (cx + 52, cy + 40)],
            hexc("#8b6b4a"))
    polygon([(cx - 6, cy - 34), (cx + 8, cy - 12), (cx - 18, cy - 15)],
            hexc("#e8e2d6"))
    circle(cx, cy + 26, 16, hexc("#171a1f"))
    rect(cx - 16, cy + 26, 32, 14, hexc("#171a1f"))
    line(cx - 40, cy - 8, cx - 12, cy + 30, 5, hexc("#6b4b2a"))
    polygon([(cx - 52, cy - 2), (cx - 40, cy - 14), (cx - 24, cy - 18),
             (cx - 40, cy - 8)], hexc("#9aa3ad"))


def icon_gavel(cx, cy):
    rect(cx - 44, cy + 26, 60, 12, hexc("#5b3a29"))
    rect(cx - 36, cy + 20, 44, 8, hexc("#7a5238"))
    # handle runs from the middle of the head down to the right
    line(cx - 10, cy - 16, cx + 38, cy + 18, 7, hexc("#7a5238"))
    polygon([(cx - 34, cy - 12), (cx - 14, cy - 40), (cx + 8, cy - 24),
             (cx - 12, cy + 4)], hexc("#4a2f20"))
    rect(cx - 44, cy + 26, 60, 12, hexc("#5b3a29"))


def icon_candle(cx, cy):
    rect(cx - 40, cy + 34, 80, 8, hexc("#3b3f46"))
    rect(cx - 13, cy - 6, 26, 40, WHITE)
    rect(cx - 13, cy - 6, 26, 4, hexc("#e3dccf"))
    line(cx, cy - 6, cx, cy - 13, 2, DARK)
    circle(cx, cy - 22, 8, FLAME)
    polygon([(cx - 8, cy - 22), (cx, cy - 44), (cx + 8, cy - 22)], FLAME)
    circle(cx, cy - 20, 4, FLAME2)


def icon_ballot(cx, cy):
    rect(cx - 38, cy - 4, 76, 46, hexc("#2e7d4f"))
    rect(cx - 38, cy - 8, 76, 8, hexc("#256641"))
    rect(cx - 20, cy - 6, 40, 4, hexc("#0e2a1a"))
    polygon([(cx - 14, cy - 4), (cx - 20, cy - 46), (cx + 18, cy - 50),
             (cx + 18, cy - 4)], WHITE)
    line(cx - 9, cy - 28, cx - 1, cy - 18, 4, hexc("#c0392b"))
    line(cx - 1, cy - 18, cx + 12, cy - 40, 4, hexc("#c0392b"))
    rect(cx - 24, cy + 14, 48, 8, hexc("#f6f1e7"))


def icon_protest(cx, cy):
    line(cx + 14, cy - 6, cx + 14, cy + 22, 4, hexc("#5b3a29"))
    rect(cx - 6, cy - 44, 44, 30, WHITE)
    rect(cx - 2, cy - 36, 36, 4, hexc("#c0392b"))
    rect(cx - 2, cy - 26, 26, 4, hexc("#c0392b"))
    for i, hx in enumerate((-36, -16, 4, 24)):
        col = (hexc("#2d3748"), hexc("#4a5568"))[i % 2]
        circle(cx + hx, cy + 14, 9, col)
        rrect(cx + hx - 12, cy + 24, 24, 20, 6, col)


# ---------------------------------------------------------------- content
DATE = "SATURDAY 5 DECEMBER 2026"
STORIES = [
    ("STRAIT OF HORMUZ", hexc("#b03a2e"), icon_tanker,
     "IRAN SAYS 5 OIL TANKERS HIT BY BLASTS AND FIRES"),
    ("DOHA FORUM", hexc("#2c5d8f"), icon_forum,
     "IRAN SAYS US FAILED ITS WAR AIMS; GUTERRES WARNS OF UN PARALYSIS"),
    ("CHINA", hexc("#b03a2e"), icon_tunnel,
     "LORRY FIRE IN FUJIAN ROAD TUNNEL KILLS 26 BUS PASSENGERS"),
    ("PAKISTAN", hexc("#7a5a2f"), icon_mine,
     "MILITANTS KILL 8 HOSTAGES AT REKO DIQ MINE"),
    ("UNITED STATES", hexc("#2c5d8f"), icon_gavel,
     "FORT HOOD GUNMAN NIDAL HASAN EXECUTED BY ARMY FIRING SQUAD"),
    ("NIGERIA", hexc("#2e7d4f"), icon_candle,
     "AMNESTY: 72 KILLED IN 3 DAYS OF ATTACKS IN PLATEAU STATE"),
    ("THE GAMBIA", hexc("#2e7d4f"), icon_ballot,
     "POLLS CLOSE AS PRESIDENT BARROW SEEKS A THIRD TERM"),
    ("LEBANON", hexc("#7a5a2f"), icon_protest,
     "HEZBOLLAH VOWS PROTESTS AGAINST GOVERNMENT 'INDEFINITELY'"),
]


def draw():
    rect(0, 0, W, H, BG)
    text_center("THE DAY IN WORLD NEWS", W / 2, 18, 3, AMBER)
    text_center(DATE, W / 2, 52, 6, WHITE)

    margin, gap, top, bottom = 16, 12, 124, 990
    cw = (W - 2 * margin - gap) / 2
    chh = (bottom - top - 3 * gap) / 4
    for i, (label, accent, icon, body) in enumerate(STORIES):
        col, row = i % 2, i // 2
        x = margin + col * (cw + gap)
        y = top + row * (chh + gap)
        rrect(x, y, cw, chh, 10, accent)
        # accent stripe = the card's own rounded left edge
        rect(x + 10, y, cw - 30, chh, CARD)
        rrect(x + cw - 30, y, 30, chh, 10, CARD)
        icon_cx, icon_cy = x + 78, y + chh / 2
        circle(icon_cx, icon_cy, 60, hexc("#e4ddd0"))
        icon(icon_cx, icon_cy)
        tx = x + 146
        tw = cw - 146 - 12
        ls = 4
        while text_width(label, ls) > tw:
            ls -= 0.5
        # largest body size whose wrapped block fits the card
        for bs in (3.5, 3, 2.5):
            pitch = 7 * bs + 7
            lines = wrap(body, bs, tw)
            block = 7 * ls + 12 + len(lines) * pitch - 7
            if block <= chh - 20:
                break
        ty = y + (chh - block) / 2
        text(label, tx, ty, ls, accent)
        ty += 7 * ls + 12
        for ln in lines:
            text(ln, tx, ty, bs, INK)
            ty += pitch

    text_center("AS REPORTED ON 5 DEC 2026 BY AL JAZEERA, EURONEWS, MORNING STAR",
                W / 2, 1000, 2, GREY)


# ---------------------------------------------------------------- output
def downsample():
    out = bytearray(W * H * 3)
    row = CW * 3
    n = SS * SS
    for y in range(H):
        base = y * SS * row
        rows = [buf[base + k * row: base + (k + 1) * row] for k in range(SS)]
        o = y * W * 3
        for x in range(W):
            for c in range(3):
                s = 0
                xi = x * SS * 3 + c
                for r in rows:
                    for j in range(SS):
                        s += r[xi + j * 3]
                out[o + x * 3 + c] = (s + n // 2) // n
    return out


def write_png(path, pix):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pix[y * stride:(y + 1) * stride]

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    draw()
    here = os.path.dirname(os.path.abspath(__file__))
    write_png(os.path.join(here, "entry.png"), downsample())
