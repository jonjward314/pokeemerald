"""Designs for the five new android Pokemon that join Zeroid.

Each design is a function (cv, f, back) that draws onto a pixelart.Canvas:
f is the front animation frame (0 or 1), back is True for the back sprite
(skip the face, the canvas is already mirrored and enlarged).
"""
from pixelart import WHITE, ACCENT, OUT


def leaf(cx, cy, length, width, ang):
    """Pointed leaf / blade polygon from (cx,cy) along angle ang (degrees)."""
    import math
    a = math.radians(ang)
    dx, dy = math.cos(a), math.sin(a)
    px, py = -dy, dx
    pts = []
    for t, w in ((0, 0.15), (0.25, 0.8), (0.55, 1.0), (0.8, 0.6), (1.0, 0.0)):
        pts.append((cx + dx * length * t + px * width * w, cy + dy * length * t + py * width * w))
    for t, w in ((0.8, 0.6), (0.55, 1.0), (0.25, 0.8)):
        pts.append((cx + dx * length * t - px * width * w, cy + dy * length * t - py * width * w))
    return pts


def eyes(cv, cx, cy, gap, col, tall=3):
    for sx in (-1, 1):
        x = int(cx + sx * gap)
        for k in range(tall):
            cv.dot(x, cy + k, OUT if k else col)
        cv.dot(x - sx, cy + 1, col)
        cv.dot(x, cy, WHITE)


# ---------------------------------------------------------------------------
# VERDAGALE: Flying/Grass. Slim green guardian with leaf wings and twin
# leaf sabers; white face plate and a magenta forehead gem.
VERDAGALE = dict(
    normal=[(152, 208, 160), (24, 32, 32),
            (32, 96, 56), (64, 152, 72), (136, 208, 104),
            (152, 152, 176), (208, 208, 224), (244, 244, 248),
            (40, 128, 104), (88, 192, 136), (176, 236, 168),
            (176, 112, 88), (232, 168, 128), (248, 212, 176),
            (255, 255, 255), (232, 48, 120)],
    shiny={2: (40, 72, 128), 3: (72, 120, 200), 4: (144, 184, 240),
           8: (64, 104, 176), 9: (112, 160, 224), 10: (192, 224, 248), 15: (248, 160, 32)},
    category='TEMPEST', height=16, weight=420, color='BODY_COLOR_GREEN',
)


def verdagale(cv, f, back):
    up = -1 if f else 0
    # leaf wings behind
    for sx, ang in ((-1, 205), (1, -25)):
        cv.poly(leaf(32 + sx * 5, 27, 26, 7, ang - sx * 6 * f), 'C', soft=3)
        cv.poly(leaf(32 + sx * 5, 31, 20, 5, ang + sx * 20), 'C', soft=2)
    # legs and boots
    for sx in (-1, 1):
        cv.capsule(32 + sx * 4, 42, 32 + sx * 6, 54, 3.2, 3.0, 'A')
        cv.poly([(32 + sx * 3, 53), (32 + sx * 9, 53), (32 + sx * 10, 61), (32 + sx * 2, 61)], 'B', soft=2)
    # torso
    cv.poly([(24, 27), (40, 27), (37, 44), (27, 44)], 'A', soft=4)
    if not back:
        cv.poly([(28, 28), (36, 28), (32, 37)], 'B', soft=2)
    cv.ellipse(32, 43, 6, 3, 'B')
    # arms with sabers
    for sx in (-1, 1):
        hx, hy = 32 + sx * 13, 41 + up
        cv.ellipse(32 + sx * 9, 28, 4, 3.5, 'B', shine=0.04)
        cv.capsule(32 + sx * 9, 29, hx, hy, 2.6, 2.4, 'A')
        if not back:
            cv.capsule(hx, hy, hx + sx * 7, hy - 16 + 3 * f, 1.4, 1.0, 'C', shine=0.15)
        cv.ellipse(hx, hy, 2.3, 2.3, 'B')
    # head + helmet with swept fins
    for sx in (-1, 1):
        cv.poly(leaf(32 + sx * 5, 13, 15, 3.5, -90 + sx * 35), 'A', soft=2)
    cv.ellipse(32, 18, 9, 9, 'A', shine=0.03)
    if not back:
        cv.ellipse(32, 21, 6.5, 5.5, 'D')
        cv.poly([(26, 23), (38, 23), (36, 27), (28, 27)], 'B', soft=2)
        cv.dot(32, 13, ACCENT); cv.dot(31, 13, ACCENT); cv.dot(32, 14, ACCENT); cv.dot(31, 14, WHITE)
        eyes(cv, 31.5, 19, 2.5, 9)


# ---------------------------------------------------------------------------
# CINDERFIST: Fighting/Fire. Stocky crimson brawler with huge gauntlet
# fists, gold horns and a flame crest.
CINDERFIST = dict(
    normal=[(152, 208, 160), (32, 16, 24),
            (120, 24, 32), (192, 48, 48), (240, 112, 88),
            (136, 96, 24), (216, 168, 48), (248, 224, 128),
            (208, 64, 16), (248, 144, 32), (248, 224, 96),
            (48, 48, 64), (88, 88, 112), (144, 144, 168),
            (255, 255, 255), (72, 208, 248)],
    shiny={2: (40, 40, 48), 3: (72, 72, 88), 4: (128, 128, 144),
           8: (40, 96, 200), 9: (64, 160, 248), 10: (176, 232, 255), 15: (248, 64, 48)},
    category='BLAZEFIST', height=17, weight=1450, color='BODY_COLOR_RED',
)


def cinderfist(cv, f, back):
    up = -2 if f else 0
    # flame crest behind head
    cv.poly([(26, 12), (24, 2 + f), (29, 7), (32, 0 - f), (35, 7), (40, 2 + f), (38, 12)], 'C', soft=2)
    # legs
    for sx in (-1, 1):
        cv.capsule(32 + sx * 6, 44, 32 + sx * 8, 54, 4.2, 4.0, 'D')
        cv.poly([(32 + sx * 4, 53), (32 + sx * 13, 53), (32 + sx * 13, 61), (32 + sx * 3, 61)], 'A', soft=2)
    # torso, wide and heavy
    cv.poly([(19, 26), (45, 26), (41, 46), (23, 46)], 'A', soft=5)
    if not back:
        cv.poly([(27, 30), (37, 30), (35, 39), (29, 39)], 'D', soft=2)
        cv.ellipse(32, 34, 2.5, 2.5, 'C', shine=0.1)
    cv.capsule(24, 45, 40, 45, 3, 3, 'B')
    # gauntlet fists with flames
    for sx in (-1, 1):
        fx, fy = 32 + sx * 19, 40 + up * (1 if sx < 0 else 0)
        cv.ellipse(32 + sx * 13, 25, 6.5, 5, 'B', shine=0.05)
        cv.capsule(32 + sx * 14, 28, fx, fy - 3, 3.5, 3.5, 'D')
        cv.poly([(fx - 5, fy + 4), (fx, fy + 12 - f * 2), (fx + 5, fy + 4)], 'C', soft=2)
        cv.ellipse(fx, fy, 7.5, 7, 'A', shine=0.05)
        cv.capsule(fx - 4, fy - 3, fx + 4, fy - 3, 1.6, 1.6, 'B')
    # head + gold horns
    for sx in (-1, 1):
        cv.poly([(32 + sx * 5, 13), (32 + sx * 15, 6), (32 + sx * 8, 17)], 'B', soft=2)
    cv.ellipse(32, 17, 9, 8.5, 'A', shine=0.03)
    if not back:
        cv.poly([(25, 17), (39, 17), (37, 25), (27, 25)], 'D', soft=2)
        for sx in (-1, 1):
            x = int(32 + sx * 3 - (1 if sx < 0 else 0))
            cv.dot(x, 19, ACCENT); cv.dot(x - sx, 19, ACCENT); cv.dot(x, 20, OUT); cv.dot(x - sx, 20, OUT)
        cv.dot(31, 23, OUT); cv.dot(32, 23, OUT)


# ---------------------------------------------------------------------------
# GLACILANCE: Ice/Water. Graceful blue guardian with fin crest, a flowing
# fish-tail skirt and an ice-crystal lance.
GLACILANCE = dict(
    normal=[(152, 208, 160), (16, 24, 48),
            (32, 64, 152), (56, 112, 216), (120, 176, 248),
            (104, 160, 200), (176, 224, 240), (236, 248, 255),
            (168, 48, 104), (224, 96, 152), (248, 168, 200),
            (176, 112, 96), (232, 176, 144), (248, 216, 192),
            (255, 255, 255), (224, 40, 56)],
    shiny={2: (96, 40, 136), 3: (152, 80, 200), 4: (208, 152, 240),
           8: (32, 128, 120), 9: (64, 184, 168), 10: (152, 232, 216), 15: (248, 200, 40)},
    category='HALBERD', height=16, weight=520, color='BODY_COLOR_BLUE',
)


def glacilance(cv, f, back):
    # lance behind body, from lower left to upper right
    lx0, ly0, lx1, ly1 = 14, 60, 50, 6 - f
    cv.capsule(lx0, ly0, lx1, ly1, 1.4, 1.4, 'C')
    cv.poly([(lx1 - 4, ly1 + 5), (lx1 + 5, ly1 - 6), (lx1 + 4, ly1 + 3)], 'B', soft=2, shine=0.2)
    cv.poly([(lx1 - 1, ly1 + 1), (lx1 + 10, ly1 - 9 - f), (lx1 + 7, ly1 + 6)], 'B', soft=3, shine=0.2)
    # fish-tail skirt
    sw = f
    cv.poly([(26, 40), (38, 40), (41 + sw, 52), (46 + sw, 61), (34, 56), (30, 56), (18 - sw, 61), (23 - sw, 52)], 'A', soft=4)
    cv.poly([(29, 44), (35, 44), (34, 55), (30, 55)], 'B', soft=2)
    # torso
    cv.poly([(25, 26), (39, 26), (37, 42), (27, 42)], 'A', soft=4)
    if not back:
        cv.ellipse(32, 31, 2.5, 2.5, 'C', shine=0.15)
    # arms: left hand on lance, right on hip
    cv.ellipse(23, 27, 4, 3.5, 'B', shine=0.05)
    cv.ellipse(41, 27, 4, 3.5, 'B', shine=0.05)
    cv.capsule(23, 29, 25, 40, 2.3, 2.1, 'A')
    cv.capsule(41, 29, 44, 33 - f, 2.3, 2.1, 'A')
    cv.ellipse(25, 40, 2.4, 2.4, 'B')
    cv.ellipse(44, 33 - f, 2.4, 2.4, 'B')
    # head with fins
    for sx in (-1, 1):
        cv.poly([(32 + sx * 7, 15), (32 + sx * 16, 9), (32 + sx * 14, 16), (32 + sx * 8, 21)], 'C', soft=2)
    cv.poly([(29, 11), (32, -1 + f), (35, 11)], 'C', soft=2)
    cv.ellipse(32, 17, 8.5, 8.5, 'A', shine=0.03)
    if not back:
        cv.ellipse(32, 20, 6, 5.5, 'D')
        cv.dot(32, 13, ACCENT); cv.dot(31, 13, ACCENT); cv.dot(31, 12, WHITE)
        eyes(cv, 31.5, 18, 2.5, 3)
        cv.dot(31, 23, 11); cv.dot(32, 23, 11)


# ---------------------------------------------------------------------------
# DUSKUNAI: Ghost/Normal. Hooded shadow ninja with one glowing eye, a long
# red scarf, a wispy ghost tail instead of legs and a giant shuriken.
DUSKUNAI = dict(
    normal=[(152, 208, 160), (16, 8, 24),
            (40, 24, 64), (80, 48, 112), (128, 96, 168),
            (112, 104, 152), (176, 168, 216), (228, 224, 248),
            (136, 24, 40), (208, 48, 56), (248, 120, 104),
            (72, 80, 96), (128, 136, 152), (196, 204, 220),
            (255, 255, 255), (255, 72, 64)],
    shiny={2: (24, 48, 48), 3: (48, 88, 88), 4: (96, 144, 136),
           8: (40, 72, 160), 9: (72, 120, 224), 10: (152, 192, 248), 15: (96, 248, 120)},
    category='SHINOBI', height=14, weight=280, color='BODY_COLOR_PURPLE',
)


def duskunai(cv, f, back):
    import math
    # giant shuriken behind, turns between frames
    cx, cy = 44, 30
    for k in range(4):
        a = math.radians(k * 90 + 45 * f + 20)
        tip = (cx + math.cos(a) * 17, cy + math.sin(a) * 17)
        l = (cx + math.cos(a + 1.15) * 5, cy + math.sin(a + 1.15) * 5)
        r = (cx + math.cos(a - 0.35) * 4, cy + math.sin(a - 0.35) * 4)
        cv.poly([r, tip, l], 'D', soft=2, shine=0.08)
    cv.ellipse(cx, cy, 4, 4, 'D')
    # scarf tail streaming left
    w = 2 * f
    cv.poly([(24, 24), (10, 30 - w), (3, 38 - w), (12, 36 - w), (20, 31), (26, 28)], 'C', soft=2)
    # ghost tail
    cv.poly([(25, 40), (39, 40), (37, 50), (31, 56), (27 + f, 62), (25, 52)], 'B', soft=4)
    # torso
    cv.poly([(24, 26), (40, 26), (38, 42), (26, 42)], 'A', soft=4)
    cv.capsule(26, 41, 38, 41, 2, 2, 'D')
    # arms crossed in a ninja pose
    cv.ellipse(23, 28, 3.6, 3.3, 'A', shine=0.05)
    cv.ellipse(41, 28, 3.6, 3.3, 'A', shine=0.05)
    cv.capsule(23, 30, 36, 35 - f, 2.3, 2.1, 'A')
    cv.capsule(41, 30, 28, 35 - f, 2.3, 2.1, 'A')
    cv.ellipse(36, 35 - f, 2, 2, 'D'); cv.ellipse(28, 35 - f, 2, 2, 'D')
    # scarf around neck
    cv.capsule(25, 25, 39, 25, 3, 3, 'C')
    # hooded head
    cv.poly([(24, 20), (32, 5), (40, 20), (38, 24), (26, 24)], 'A', soft=4)
    cv.ellipse(32, 17, 8, 7.5, 'A', shine=0.03)
    if not back:
        cv.poly([(25, 15), (39, 15), (38, 20), (26, 20)], 'D', soft=1, flat=0)
        for x in range(29, 36):
            cv.dot(x, 17, OUT)
        for x in range(30, 34):
            cv.dot(x, 17, ACCENT)
        cv.dot(31, 17, WHITE)


# ---------------------------------------------------------------------------
# REPLIX: Psychic/Steel. Gleaming white-and-gold replica android with blade
# wings, a blue psychic core and an arm cannon.
REPLIX = dict(
    normal=[(152, 208, 160), (24, 24, 48),
            (144, 152, 184), (204, 212, 232), (248, 248, 255),
            (144, 104, 24), (224, 176, 48), (248, 232, 128),
            (32, 72, 184), (64, 128, 240), (144, 200, 255),
            (176, 120, 96), (232, 176, 144), (248, 216, 192),
            (255, 255, 255), (232, 40, 64)],
    shiny={2: (40, 40, 56), 3: (72, 72, 96), 4: (120, 120, 152),
           8: (144, 32, 176), 9: (200, 72, 232), 10: (232, 160, 248), 15: (64, 224, 120)},
    category='REPLICA', height=18, weight=1150, color='BODY_COLOR_WHITE',
)


def replix(cv, f, back):
    # blade wings: three gold feathers each side
    for sx in (-1, 1):
        for k, (ln, ang) in enumerate(((24, -60), (22, -30), (17, -5))):
            a = 180 - ang if sx < 0 else ang
            a += sx * 4 * f * (k - 1)
            cv.poly(leaf(32 + sx * 6, 28, ln, 4, a if sx > 0 else a + 0), 'B' if k != 1 else 'A', soft=2)
    # legs
    for sx in (-1, 1):
        cv.capsule(32 + sx * 4, 43, 32 + sx * 6, 54, 3.4, 3.2, 'A')
        cv.poly([(32 + sx * 2, 53), (32 + sx * 10, 53), (32 + sx * 10, 61), (32 + sx * 2, 61)], 'B', soft=2)
    # torso
    cv.poly([(23, 26), (41, 26), (38, 45), (26, 45)], 'A', soft=4, shine=0.03)
    if not back:
        cv.poly([(27, 28), (37, 28), (32, 38)], 'B', soft=2)
        cv.ellipse(32, 32, 3, 3, 'C', shine=0.2)
    cv.capsule(26, 44, 38, 44, 2.2, 2.2, 'C')
    # left arm open, right arm cannon pointing forward-down
    cv.ellipse(22, 27, 4.5, 4, 'B', shine=0.06)
    cv.ellipse(42, 27, 4.5, 4, 'B', shine=0.06)
    cv.capsule(22, 29, 18, 40 - f, 2.4, 2.2, 'A')
    cv.ellipse(18, 40 - f, 2.4, 2.4, 'C')
    cv.capsule(42, 29, 46, 40, 2.6, 4.2, 'A', shine=0.05)
    if not back:
        cv.ellipse(46.5, 41, 3, 2.4, 'C', shine=0.25 if f else 0.05)
    # head: white helmet with gold V crest
    cv.ellipse(32, 17, 9, 9, 'A', shine=0.05)
    for sx in (-1, 1):
        cv.poly([(32, 13), (32 + sx * 11, 3), (32 + sx * 4, 14)], 'B', soft=2)
    if not back:
        cv.ellipse(32, 20, 6.5, 5.5, 'D')
        cv.poly([(29, 10), (35, 10), (32, 15)], 'B', soft=1)
        cv.dot(32, 11, ACCENT); cv.dot(31, 11, ACCENT); cv.dot(31, 12, ACCENT); cv.dot(32, 12, ACCENT); cv.dot(31, 11, WHITE)
        eyes(cv, 31.5, 19, 2.5, 9)
        cv.dot(31, 23, 11); cv.dot(32, 23, 11)


DESIGNS = {
    'verdagale': (verdagale, VERDAGALE),
    'cinderfist': (cinderfist, CINDERFIST),
    'glacilance': (glacilance, GLACILANCE),
    'duskunai': (duskunai, DUSKUNAI),
    'replix': (replix, REPLIX),
}
