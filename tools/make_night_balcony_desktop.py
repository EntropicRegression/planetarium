"""Draws the desktop (16:9) edition of the "night balcony" pack: the same pixel-art night view
of Taipei 101 as tools/make_night_balcony.py, laid out again for a landscape screen.

Not a stretched or extended copy of the phone pack. Everything is drawn again with the same
palette and the same drawing code, on a 480 x 270 grid scaled up 4x without smoothing
(1920 x 1080). Taipei 101 and the city around it are the phone pack's own pixels; the sky,
the hill and the balcony are composed for the wide frame.

Layout rules for a desktop wallpaper:
  - the subjects (tower, moon, cat) stay in the middle and right: desktop icons sit on the
    left and the taskbar along the bottom;
  - with a 21:9 screen the canvas is cropped about 12% at the top and bottom, so nothing that
    matters is in those bands;
  - the nearest layer moves by about 7% (the pack's parallax), which the player covers by
    zooming the layer; the subjects keep clear of that edge band too.

    python tools/make_night_balcony_desktop.py              # writes desktop-player/samples/night-balcony
    python tools/make_night_balcony_desktop.py preview.png  # also writes all layers flattened

GPL-3.0-or-later.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_night_balcony as base  # noqa: E402  (the phone pack's generator)

rgb, Canvas, BAYER, CAT = base.rgb, base.Canvas, base.BAYER, base.CAT
PW, PH = base.W, base.H   # the phone pack's grid (180 x 400); grid() below changes base.W / base.H

W, H, SCALE = 480, 270, 4
OUT = os.path.join(os.path.dirname(__file__), '..', 'desktop-player', 'samples', 'night-balcony')

# The distant layers (far, tower, city, hill) are drawn on the phone pack's 400-row grid, where
# the horizon is at y = 300, and rows DY..DY+H are kept: the horizon lands at y = 200.
DY = 100
HORIZON = base.HORIZON - DY
TOWER_X = 286                       # 60% across
CITY_DX = TOWER_X - base.TOWER_X    # where the phone pack's skyline goes, kept beside the tower


def grid(width, height):
    """Points the base module's Canvas at a grid size (its methods read W and H from there)."""
    base.W, base.H = width, height


def crop(canvas, top):
    out = Canvas()
    out.rows = [list(row) for row in canvas.rows[top:top + H]]
    return out


# ------------------------------------------------------------------ sky

def draw_sky():
    grid(W, H)
    c = Canvas()
    rng = random.Random(1011)
    # The phone pack's bands, squeezed into the shorter sky (horizon at 200 instead of 300).
    bands = ['#060a22', '#0a0f30', '#10143e', '#1a1a4e', '#2a1f5c', '#40266a', '#5e2f72', '#863c72', '#b24e6c', '#d8686a', '#ee8a55', '#f6a85a']
    stops = [round(s * HORIZON / base.HORIZON) for s in [0, 63, 115, 158, 192, 220, 243, 259, 270, 279, 287, 296]]
    colors = [rgb(b) for b in bands]
    for y in range(H):
        i = 0
        while i < len(stops) - 2 and y >= stops[i + 1]:
            i += 1
        t = max(0.0, min(1.0, (y - stops[i]) / max(1, stops[i + 1] - stops[i])))
        for x in range(W):
            pick = i + 1 if t * 16 > BAYER[y % 4][x % 4] + 0.5 else i
            c.rows[y][x] = colors[min(pick, len(colors) - 1)]

    # Stars at the phone pack's density, above the dusk glow.
    top = round(215 * HORIZON / base.HORIZON)
    for _ in range(round(130 * (W * top) / (PW * 215))):
        x, y = rng.randrange(W), rng.randrange(0, top)
        c.set(x, y, rgb(rng.choice(['#ffffff', '#cfd8ff', '#fff2c8', '#9aa6e0', '#7c86c4'])))
    for x, y in [(70, 58), (150, 96), (330, 52), (430, 88), (248, 122), (24, 104), (392, 132)]:
        for dx, dy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
            c.set(x + dx, y + dy, rgb('#ffffff' if (dx, dy) == (0, 0) else '#aab6f0'))

    def streak(cx, cy, length, rows, tint, strength):
        tr, tg, tb, _ = rgb(tint)
        for j in range(rows):
            shrink = j * length // (rows * 3) + rng.randrange(0, 6)
            x0 = cx - length // 2 + shrink + j * 2
            x1 = cx + length // 2 - shrink + j * 2
            k = strength * (1.0 - 0.5 * j / rows)
            for x in range(x0, x1):
                edge = min(x - x0, x1 - 1 - x)
                if edge < 5 and (x + cy + j) % 2:
                    continue
                if (x * 5 + (cy + j) * 3) % 7 == 0:
                    continue
                r, g, b, _ = c.get(x, cy + j)
                c.set(x, cy + j, (round(r + (tr - r) * k), round(g + (tg - g) * k), round(b + (tb - b) * k), 255))

    # The same wind-streaked clouds, spread over the width.
    for cx, cy, length, rows, tint, strength in [
        (340, 80, 150, 3, '#6a3a8a', 0.45), (90, 98, 130, 4, '#8a3a7a', 0.45),
        (380, 115, 190, 5, '#b0406a', 0.5), (130, 131, 170, 4, '#c8485e', 0.5),
        (410, 145, 150, 5, '#d85a58', 0.55), (200, 157, 200, 4, '#e86a50', 0.55),
        (430, 168, 120, 3, '#f0804c', 0.6), (70, 176, 110, 3, '#f28a4e', 0.6),
    ]:
        streak(cx, cy, length, rows, tint, strength)

    # The full moon, left of the tower this time so the right side is not crowded.
    mx, my, r = 206, 74, 11
    for y in range(my - r - 5, my + r + 6):
        for x in range(mx - r - 5, mx + r + 6):
            d = math.hypot(x - mx, y - my)
            if d <= r:
                c.set(x, y, rgb('#f6efcf' if (x - mx) + (y - my) < 5 else '#ddd3a8'))
            elif d <= r + 4 and (x + y) % 2 == 0:
                c.set(x, y, rgb('#3b3f86'))
    for cx, cy, cr in [(mx - 4, my - 4, 2), (mx + 4, my + 4, 2), (mx - 1, my + 6, 1), (mx + 6, my - 5, 1)]:
        for y in range(cy - cr, cy + cr + 1):
            for x in range(cx - cr, cx + cr + 1):
                if math.hypot(x - cx, y - cy) <= cr:
                    c.set(x, y, rgb('#c9bf94'))
    return c


# ------------------------------------------------------------------ far, tower, city, hill

def draw_far():
    grid(W, PH)
    return crop(base.draw_far(), DY)


def draw_tower():
    grid(W, PH)
    base.TOWER_X = TOWER_X
    return crop(base.draw_tower(), DY)


def draw_city():
    """A low carpet of buildings across the width, with the phone pack's skyline (the buildings
    that stand out, beside the tower) set into it unchanged."""
    grid(PW, PH)
    phone = base.draw_city()
    grid(W, PH)
    c = Canvas()
    rng = random.Random(2025)
    walls = [rgb('#0e1230'), rgb('#131a3e'), rgb('#0b0f28'), rgb('#171436')]
    lights = ['#ffd98a', '#ffc56a', '#ffb060', '#ff9a50', '#fff0b8', '#9fe8ff', '#ff9ac0', '#ffffff']
    x = -3
    while x < W:
        width = rng.randrange(4, 10)
        top = rng.randrange(base.HORIZON - 12, base.HORIZON + 8)
        c.rect(x, top, x + width, PH, rng.choice(walls))
        c.rect(x, top, x + width, top + 1, rgb('#2a3470'))
        lit = rng.uniform(0.3, 0.6)
        for wy in range(top + 2, base.HORIZON + 40, 2):
            for wx in range(x + 1, x + width - 1, 2):
                if rng.random() < lit:
                    c.set(wx, wy, rgb(rng.choice(lights)))
        x += width + rng.randrange(0, 2)
    for y in range(PH):
        c.rows[y][CITY_DX:CITY_DX + PW] = phone.rows[y]
    # A couple of extra mid-rises on the left half, so it is not flat (kept low: icons go there).
    for x0, x1, top, wall in [(40, 48, 288, walls[1]), (118, 126, 285, walls[0]), (170, 177, 290, walls[3])]:
        c.rect(x0, top, x1, PH, wall)
        c.rect(x0, top, x1, top + 1, rgb('#2a3470'))
        for wy in range(top + 2, base.HORIZON + 40, 2):
            for wx in range(x0 + 1, x1 - 1, 2):
                if rng.random() < 0.5:
                    c.set(wx, wy, rgb(rng.choice(lights[:5])))
    c.rect(121, 282, 123, 285, rgb('#ff4a4a'))
    return crop(c, DY)


def draw_hill():
    grid(W, PH)
    c = Canvas()
    rng = random.Random(56)
    shade, leaf = rgb('#06080f'), rgb('#0c1418')
    tops = []
    for x in range(W):
        # Higher at both edges, lowest under the tower, so the city shows above it.
        u = (x - TOWER_X) / (W * 0.6)
        top = int(334 - 9 * (1 - min(1.0, u * u)) + 2.5 * math.sin(x / 13.0 + 1.3) + 1.5 * math.sin(x / 4.0))
        tops.append(top)
        c.rect(x, top, x + 1, PH, shade)
    for x in range(W):
        if rng.random() < 0.35:
            c.set(x, tops[x] - 1, shade)
        for y in range(tops[x], PH):
            if rng.random() < 0.12:
                c.set(x, y, leaf)
    for i in range(40):
        t = i / 39.0
        x = round(40 + 300 * t + 18 * math.sin(t * 7.0))
        y = round(342 + 26 * t)
        c.set(x, y, rgb('#ff9a40'))
        if i % 3 == 0:
            c.set(x + 1, y, rgb('#ffd98a'))
    for _ in range(round(70 * W / PW * 0.6)):
        x = rng.randrange(W)
        y = rng.randrange(tops[x] + 5, 370)
        tone = rng.choice(['#8aff9a', '#8aff9a', '#ffd98a', '#ffd98a', '#ffb060', '#dfe6ff'])
        c.set(x, y, rgb(tone))
        if rng.random() < 0.3:
            c.set(x + 1, y, rgb(tone))
    for x0, y0 in [(150, 352), (300, 358), (420, 350)]:
        for dx in range(0, 12, 2):
            c.set(x0 + dx, y0, rgb('#fff0b8'))
            c.set(x0 + dx, y0 + 3, rgb('#ffd98a'))
    return crop(c, DY)


# ------------------------------------------------------------------ balcony and cat

RAIL, RAIL_BASE = 222, 258
AC_X0, AC_X1 = 372, 412            # the cat's perch, right of centre (77..86%)
AC_TOP = RAIL - 20
CAT_X, CAT_Y = AC_X0 + 2, AC_TOP - len(CAT)
TAIL_BOX = (CAT_X - 2, CAT_Y + 32, 20, 14)
EARS_BOX = (CAT_X + 16, CAT_Y, 16, 3)
TAIL_FRAMES = base.TAIL_FRAMES


def draw_balcony(tail_swing=0.0, ear_flick=False):
    grid(W, H)
    c = Canvas()
    wood, wood_dark, wood_light = rgb('#1c1412'), rgb('#110b0a'), rgb('#2c201c')
    metal, metal_light = rgb('#0a0b16'), rgb('#323a6c')

    # The eave, shallower than on the phone: a 21:9 screen crops most of it anyway.
    under = 24
    mid = W // 2
    c.rect(0, 0, W, under, rgb('#0a0910'))
    c.rect(0, 8, W, 11, rgb('#15111c'))
    c.rect(0, 11, W, 12, rgb('#06050a'))
    for xb in range(2, W, 16):
        xt = mid + (xb - mid) * 1.5
        for y in range(under):
            x = round(xt + (xb - xt) * y / (under - 1))
            c.rect(x, y, x + 4, y + 1, rgb('#1d1927'))
            c.set(x, y, rgb('#322b40'))
            c.set(x + 4, y, rgb('#050408'))
    c.rect(0, under, W, under + 4, rgb('#231b2b'))
    c.rect(0, under, W, under + 1, rgb('#40324a'))
    c.rect(0, under + 4, W, under + 6, rgb('#101226'))
    for cx in range(5, W + 5, 10):
        cy = under + 7
        for y in range(cy - 4, cy + 5):
            for x in range(cx - 4, cx + 5):
                d = math.hypot(x - cx, y - cy)
                if d <= 4.3:
                    rim = d > 3.2 and y >= cy
                    c.set(x, y, rgb('#4c5480') if rim else rgb('#191d34'))
        c.set(cx, cy, rgb('#2c3256'))
    eave = under + 11

    # Wind chime, between the tower and the cat.
    fx, fy = 336, eave
    c.rect(fx, fy - 2, fx + 1, fy + 7, metal)
    for i, half in enumerate([2, 3, 4, 4, 4, 4]):
        for x in range(fx - half, fx + half + 1):
            c.set(x, fy + 7 + i, rgb('#9fe8ff', 215))
    c.set(fx - 2, fy + 9, rgb('#ffffff'))
    c.set(fx - 2, fy + 10, rgb('#ffffff'))
    c.rect(fx - 4, fy + 13, fx + 5, fy + 14, rgb('#5fb8d8'))
    c.rect(fx, fy + 14, fx + 1, fy + 20, metal)
    c.rect(fx - 2, fy + 20, fx + 3, fy + 36, rgb('#f2f0e0'))
    c.rect(fx - 1, fy + 24, fx + 2, fy + 26, rgb('#e0483a'))
    c.rect(fx, fy + 28, fx + 1, fy + 33, rgb('#e0483a'))

    # Floor strip, railing (top rail, balusters, bottom rail, three posts).
    rail, bottom = RAIL, RAIL_BASE
    c.rect(0, bottom + 4, W, H, wood)
    c.rect(0, bottom + 4, W, bottom + 5, wood_dark)
    for x in range(0, W, 5):
        if (x * 7) % 11 < 4:
            c.set(x, bottom + 7, wood_light)
    for x in range(4, W - 3, 9):
        c.rect(x, rail + 5, x + 2, bottom, metal)
        c.rect(x, rail + 5, x + 1, bottom, rgb('#141628'))
    c.rect(0, bottom, W, bottom + 4, metal)
    c.rect(0, bottom, W, bottom + 1, rgb('#1c2040'))
    for x in (9, 236, W - 13):
        c.rect(x, rail - 4, x + 4, bottom + 4, metal)
        c.rect(x, rail - 4, x + 4, rail - 3, metal_light)
    c.rect(0, rail, W, rail + 5, metal)
    c.rect(0, rail, W, rail + 1, metal_light)

    # Potted plant on the floor, left of centre.
    px, py = 150, bottom - 29
    for cx, cy, r in [(px, py, 7), (px - 6, py + 6, 5), (px + 6, py + 5, 5), (px + 2, py - 8, 5), (px - 3, py - 5, 4)]:
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if math.hypot(x - cx, y - cy) <= r:
                    tone = '#123626' if (x * 3 + y * 5) % 7 > 2 else '#1f5a3c'
                    if (x + y) % 9 == 0:
                        tone = '#3c8a58'
                    c.set(x, y, rgb(tone))
    c.rect(px - 1, py + 8, px + 1, py + 18, rgb('#2a1a12'))
    c.rect(px - 8, py + 16, px + 9, py + 19, rgb('#8a4632'))
    for i, y in enumerate(range(py + 19, py + 35)):
        half = 7 - i // 5
        c.rect(px - half, y, px + half + 1, y + 1, rgb('#6a3324'))
        c.set(px + half, y, rgb('#93503a'))

    # The air conditioner's outdoor unit, the cat's perch.
    ax0, ax1, atop = AC_X0, AC_X1, AC_TOP
    c.rect(ax0, atop, ax1, bottom + 2, rgb('#262a40'))
    c.rect(ax0, atop, ax1, atop + 2, rgb('#454c72'))
    c.rect(ax1 - 2, atop + 2, ax1, bottom + 2, rgb('#1a1d30'))
    c.rect(ax0, atop + 2, ax0 + 1, bottom + 2, rgb('#323858'))
    fx, fy, fr = ax0 + 17, atop + 22, 12
    for y in range(fy - fr, fy + fr + 1):
        for x in range(fx - fr, fx + fr + 1):
            d = math.hypot(x - fx, y - fy)
            if d <= fr:
                ring = fr - 1 < d or abs(d - 8) < 0.6 or abs(d - 4) < 0.6
                spoke = x == fx or y == fy
                c.set(x, y, rgb('#3a4064') if ring or spoke else rgb('#10121e'))
    for y in range(atop + 8, bottom - 2, 4):
        c.rect(ax0 + 33, y, ax0 + 37, y + 1, rgb('#10121e'))
    c.rect(ax0 + 4, bottom + 2, ax0 + 8, bottom + 4, rgb('#0a0b16'))
    c.rect(ax0 + 32, bottom + 2, ax0 + 36, bottom + 4, rgb('#0a0b16'))

    # The cat, as on the phone: back to us, head turned, tail hanging down the front of the unit.
    ox, oy = CAT_X, CAT_Y
    fur, rim = rgb('#05050a'), rgb('#3a4488')
    marks = {'o': rgb('#f4e04a'), 'n': rgb('#d8869a')}
    for j, line in enumerate(CAT):
        if ear_flick and j < len(base.EAR_FLICK):
            line = line[:24] + base.EAR_FLICK[j] + line[32:]
        solid = [i for i, ch in enumerate(line) if ch != '.']
        for i, ch in enumerate(line):
            if ch == '.':
                continue
            c.set(ox + i, oy + j, marks.get(ch) or (rim if i in (solid[0], solid[-1]) else fur))
    tail = [(7, 32), (6, 33), (6, 34), (5, 35), (5, 36), (5, 37), (5, 38), (5, 39), (5, 40), (6, 41), (6, 42), (7, 43), (8, 44), (9, 44), (10, 43)]
    for n, (tx, ty) in enumerate(tail):
        tx += round(tail_swing * 4.0 * n / (len(tail) - 1))
        c.rect(ox + tx, oy + ty, ox + tx + 2, oy + ty + 1, fur)
        c.set(ox + tx - 1, oy + ty, rim)
    return c


def write_strip(path, canvases, box):
    x0, y0, w, h = box
    strip = Canvas()
    strip.rows = [[canvas.rows[y0 + y][x0 + x] for canvas in canvases for x in range(w)] for y in range(h)]
    strip.png(path, scale=SCALE)


LAYERS = [
    ('sky', draw_sky),
    ('far', draw_far),
    ('tower', draw_tower),
    ('city', draw_city),
    ('hill', draw_hill),
    ('balcony', draw_balcony),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    drawn = []
    for name, draw in LAYERS:
        canvas = draw()
        assert len(canvas.rows) == H and len(canvas.rows[0]) == W, name
        canvas.png(os.path.join(OUT, name + '.png'), scale=SCALE)
        drawn.append(canvas)
        print('wrote', name + '.png')

    swings = [-1.0 + 2.0 * i / (TAIL_FRAMES - 1) for i in range(TAIL_FRAMES)]
    write_strip(os.path.join(OUT, 'cat-tail.png'), [draw_balcony(tail_swing=k) for k in swings], TAIL_BOX)
    still, flick = draw_balcony(), draw_balcony(ear_flick=True)
    write_strip(os.path.join(OUT, 'cat-ears.png'), [still, flick, still, flick, still], EARS_BOX)
    print('sprite positions (px): tail', TAIL_BOX[0] * SCALE, TAIL_BOX[1] * SCALE, ' ears', EARS_BOX[0] * SCALE, EARS_BOX[1] * SCALE)

    if len(sys.argv) > 1:
        grid(W, H)
        flat = Canvas()
        for canvas in drawn:
            for y in range(H):
                for x in range(W):
                    r, g, b, a = canvas.rows[y][x]
                    if a == 0:
                        continue
                    br, bg, bb, _ = flat.rows[y][x]
                    k = a / 255.0
                    flat.rows[y][x] = (round(r * k + br * (1 - k)), round(g * k + bg * (1 - k)), round(b * k + bb * (1 - k)), 255)
        flat.png(sys.argv[1], scale=2)
        print('wrote preview', sys.argv[1])


if __name__ == '__main__':
    main()
