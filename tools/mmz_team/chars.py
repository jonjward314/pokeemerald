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



def rot(pts, px, py, deg):
    import math
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return [(px + (x - px) * c - (y - py) * s, py + (x - px) * s + (y - py) * c) for x, y in pts]


def rp(x, y, px, py, deg):
    return rot([(x, y)], px, py, deg)[0]


# VERDAGALE: proud, graceful, aloof commander. Arms crossed with a saber
# resting on the shoulder, wings spread high, chin up, half-lidded eyes.
# Frame 2: wings flare and it sweeps a saber out to the side.
def verdagale(cv, f, back):
    for sx in (-1, 1):
        a = (-50 - 12 * f) if sx > 0 else (230 + 12 * f)
        cv.poly(leaf(32 + sx * 5, 27, 30, 7.5, a), 'C', soft=3)
        cv.poly(leaf(32 + sx * 5, 30, 24, 6, a + sx * 22), 'C', soft=3)
        cv.poly(leaf(32 + sx * 5, 32, 16, 4, a + sx * 44), 'C', soft=2)
    # long legs, together: a composed stance
    for sx in (-1, 1):
        cv.capsule(32 + sx * 3, 42, 32 + sx * 4, 54, 3.0, 2.6, 'A')
        cv.poly([(32 + sx * 2, 53), (32 + sx * 7, 53), (32 + sx * 8, 61), (32 + sx * 1, 61)], 'B', soft=2)
    cv.poly([(25, 26), (39, 26), (36, 44), (28, 44)], 'A', soft=4)
    cv.ellipse(32, 43, 5.5, 2.6, 'B')
    cv.ellipse(23, 27, 4.2, 3.6, 'B', shine=0.05)
    cv.ellipse(41, 27, 4.2, 3.6, 'B', shine=0.05)
    if not back:
        cv.poly([(28, 27), (36, 27), (32, 34)], 'B', soft=2)
    if f == 0 or back:
        # arms folded: saber blade resting up past the left shoulder
        if not back:
            cv.capsule(26, 35, 19, 13, 1.3, 0.9, 'C', shine=0.2)
        cv.capsule(23, 29, 36, 35, 2.5, 2.3, 'A')
        cv.capsule(41, 29, 27, 34, 2.5, 2.3, 'A')
        cv.ellipse(26, 35, 2.2, 2.2, 'B')
        cv.ellipse(37, 35, 2.2, 2.2, 'B')
    else:
        cv.capsule(23, 29, 31, 35, 2.5, 2.3, 'A')
        cv.ellipse(31, 35, 2.2, 2.2, 'B')
        cv.capsule(41, 29, 49, 37, 2.5, 2.3, 'A')
        cv.capsule(49, 37, 61, 50, 1.4, 0.9, 'C', shine=0.2)
        cv.ellipse(49, 37, 2.3, 2.3, 'B')
    # head held high (one pixel up), swept fins
    hy = 16
    for sx in (-1, 1):
        cv.poly(leaf(32 + sx * 5, hy - 5, 17, 3.5, -90 + sx * 30), 'A', soft=2)
    cv.ellipse(32, hy, 9, 9, 'A', shine=0.03)
    if not back:
        cv.ellipse(32, hy + 3, 6.5, 5.5, 'D')
        cv.poly([(26, hy + 5), (38, hy + 5), (36, hy + 9), (28, hy + 9)], 'B', soft=2)
        cv.dot(32, hy - 5, ACCENT); cv.dot(31, hy - 5, ACCENT); cv.dot(31, hy - 4, ACCENT); cv.dot(32, hy - 4, ACCENT); cv.dot(31, hy - 5, WHITE)
        # half-lidded eyes glancing aside: heavy lid, iris low and outward
        for x0 in (28, 34):
            cv.dot(x0, hy + 1, OUT); cv.dot(x0 + 1, hy + 1, OUT); cv.dot(x0 + 2, hy + 1, OUT)
            cv.dot(x0 + 1, hy + 2, 9); cv.dot(x0 + 2, hy + 2, OUT)
        # thin, unimpressed mouth hidden by the mask


# CINDERFIST: loud, heavy, eager brawler. Wide stance, flaming fists up by
# its head, a big open grin. Frame 2: it roars and throws a punch at you.
def cinderfist(cv, f, back):
    tall = 3 * f
    cv.poly([(25, 12), (21, 1 - tall), (28, 7), (32, -2 - tall), (36, 7), (43, 1 - tall), (39, 12)], 'C', soft=2)
    for sx in (-1, 1):
        cv.capsule(32 + sx * 6, 44, 32 + sx * 11, 54, 4.3, 4.0, 'D')
        cv.poly([(32 + sx * 7, 53), (32 + sx * 16, 53), (32 + sx * 16, 61), (32 + sx * 6, 61)], 'A', soft=2)
    cv.poly([(18, 25), (46, 25), (42, 46), (22, 46)], 'A', soft=5)
    if not back:
        cv.poly([(27, 30), (37, 30), (35, 39), (29, 39)], 'D', soft=2)
        cv.ellipse(32, 34, 2.5, 2.5, 'C', shine=0.1)
    cv.capsule(24, 45, 40, 45, 3, 3, 'B')
    for sx in (-1, 1):
        cv.ellipse(32 + sx * 13, 24, 6.5, 5, 'B', shine=0.05)

    def fist(fx, fy, r, flame):
        cv.poly([(fx - r * 0.7, fy - r * 0.4), (fx - r * 0.3, fy - r - flame), (fx, fy - r * 0.8),
                 (fx + r * 0.3, fy - r - flame - 2), (fx + r * 0.7, fy - r * 0.4)], 'C', soft=2)
        cv.ellipse(fx, fy, r, r * 0.92, 'A', shine=0.05)
        cv.capsule(fx - r * 0.55, fy - r * 0.35, fx + r * 0.55, fy - r * 0.35, 1.6, 1.6, 'B')

    # left fist up in guard
    cv.capsule(19, 27, 13, 25, 3.5, 3.5, 'D')
    fist(12, 23, 7, 8 + tall)
    if f == 0 or back:
        cv.capsule(45, 27, 51, 25, 3.5, 3.5, 'D')
        fist(52, 23, 7, 8)
    for sx in (-1, 1):
        cv.poly([(32 + sx * 5, 12), (32 + sx * 15, 4 - f), (32 + sx * 8, 16)], 'B', soft=2)
    cv.ellipse(32, 17, 9, 8.5, 'A', shine=0.03)
    if not back:
        cv.poly([(25, 16), (39, 16), (37, 26), (27, 26)], 'D', soft=2)
        # eager eyes under angry-happy brows
        for x0, d in ((28, 1), (35, -1)):
            cv.dot(x0, 17 + (1 if d > 0 else 0), OUT); cv.dot(x0 + d, 17 + (0 if d > 0 else 1), OUT)
            cv.dot(x0, 19, ACCENT); cv.dot(x0 + d, 19, ACCENT); cv.dot(x0, 20, ACCENT); cv.dot(x0 + d, 20, WHITE)
        # big open grin (wider when roaring)
        w = 3 + f
        for x in range(32 - w, 32 + w):
            cv.dot(x, 22, WHITE); cv.dot(x, 23, OUT)
            if f: cv.dot(x, 24, 2)
        cv.dot(32 - w - 1, 22, OUT); cv.dot(32 + w, 22, OUT)
    if f and not back:
        # right fist thrown at the viewer, drawn big and close
        cv.capsule(45, 27, 41, 38, 4.0, 4.5, 'D')
        fist(42, 40, 10, 6)


# GLACILANCE: playful, elegant tease. Head tilted, a wink and a smile, hand
# on hip, halberd leaning jauntily. Frame 2: blows a kiss with a little heart.
def glacilance(cv, f, back):
    lt = 3 * f
    lx0, ly0, lx1, ly1 = 10 + lt, 60, 52 - lt, 4
    cv.capsule(lx0, ly0, lx1, ly1, 1.4, 1.4, 'C')
    cv.poly([(lx1 - 4, ly1 + 6), (lx1 + 5, ly1 - 5), (lx1 + 4, ly1 + 4)], 'B', soft=2, shine=0.2)
    cv.poly([(lx1 - 1, ly1 + 2), (lx1 + 10, ly1 - 8), (lx1 + 7, ly1 + 7)], 'B', soft=3, shine=0.2)
    # fish-tail skirt, hip cocked to one side
    cv.poly([(27, 40), (39, 40), (43, 52), (48, 61), (35, 56), (31, 56), (19, 60), (24, 51)], 'A', soft=4)
    cv.poly([(30, 44), (36, 44), (35, 55), (31, 55)], 'B', soft=2)
    cv.poly([(26, 26), (39, 26), (38, 42), (27, 42)], 'A', soft=4)
    if not back:
        cv.ellipse(32.5, 31, 2.5, 2.5, 'C', shine=0.15)
    cv.ellipse(24, 27, 4, 3.5, 'B', shine=0.05)
    cv.ellipse(41, 27, 4, 3.5, 'B', shine=0.05)
    # left hand on the lance
    cv.capsule(24, 29, 25 + lt * 0.3, 40, 2.3, 2.1, 'A')
    cv.ellipse(25 + lt * 0.3, 40, 2.4, 2.4, 'B')
    if f == 0 or back:
        cv.capsule(41, 29, 45, 35, 2.3, 2.1, 'A')   # hand on hip
        cv.capsule(45, 35, 40, 39, 2.1, 2.0, 'A')
        cv.ellipse(40, 39, 2.3, 2.3, 'B')
    else:
        cv.capsule(41, 29, 44, 24, 2.3, 2.1, 'A')   # hand raised to blow a kiss
        cv.ellipse(43, 22, 2.4, 2.4, 'B')
    # tilted head
    T = 15 if not back else -8
    P = (32, 25)
    for sx in (-1, 1):
        cv.poly(rot([(32 + sx * 7, 15), (32 + sx * 16, 9), (32 + sx * 14, 16), (32 + sx * 8, 21)], *P, T), 'C', soft=2)
    cv.poly(rot([(29, 11), (32, -1), (35, 11)], *P, T), 'C', soft=2)
    hx, hy = rp(32, 17, *P, T)
    cv.ellipse(hx, hy, 8.5, 8.5, 'A', shine=0.03)
    if not back:
        fx, fy = rp(32, 20, *P, T)
        cv.ellipse(fx, fy, 6, 5.5, 'D')
        gx, gy = rp(32, 13, *P, T)
        cv.dot(int(gx), int(gy), ACCENT); cv.dot(int(gx) - 1, int(gy), ACCENT)
        # right eye open and sparkling, left eye winking (^)
        ex, ey = rp(34.5, 18, *P, T); ex, ey = int(ex), int(ey)
        cv.dot(ex, ey, 3); cv.dot(ex, ey + 1, OUT); cv.dot(ex, ey + 2, OUT); cv.dot(ex + 1, ey + 1, 3); cv.dot(ex, ey, WHITE)
        wx, wy = rp(29, 19, *P, T); wx, wy = int(wx), int(wy)
        cv.dot(wx - 1, wy + 1, OUT); cv.dot(wx, wy, OUT); cv.dot(wx + 1, wy + 1, OUT)
        # sly smile
        mx, my = rp(32, 23, *P, T); mx, my = int(mx), int(my)
        cv.dot(mx - 1, my, OUT); cv.dot(mx, my + 1, OUT); cv.dot(mx + 1, my + 1, OUT); cv.dot(mx + 2, my, OUT)
        if f:
            heart = ['.##.##.',
                     '#ab#bb#',
                     '#bbbbb#',
                     '.#bbb#.',
                     '..#b#..',
                     '...#...']
            for dy, row in enumerate(heart):
                for dx, ch in enumerate(row):
                    if ch != '.':
                        cv.dot(48 + dx, 15 + dy, {'#': OUT, 'a': WHITE, 'b': 10}[ch])


# DUSKUNAI: still, ominous assassin. Draped in a dark cloak with the scarf
# hanging dead straight, head bowed, one glowing slit of an eye.
# Frame 2: barely moves; the eye flares and the shuriken shifts.
def duskunai(cv, f, back):
    import math
    cx, cy = 45, 24
    for k in range(4):
        a = math.radians(k * 90 + 30 + 12 * f)
        tip = (cx + math.cos(a) * 16, cy + math.sin(a) * 16)
        l = (cx + math.cos(a + 1.15) * 5, cy + math.sin(a + 1.15) * 5)
        r = (cx + math.cos(a - 0.35) * 4, cy + math.sin(a - 0.35) * 4)
        cv.poly([r, tip, l], 'D', soft=2, shine=0.08)
    cv.ellipse(cx, cy, 3.5, 3.5, 'D')
    # scarf tail hanging straight down behind
    cv.poly([(23, 25), (27, 25), (25, 48), (21, 50)], 'C', soft=2)
    # wispy tail fading out below the cloak
    cv.poly([(26, 46), (38, 46), (35, 55), (32, 63), (29, 55)], 'B', soft=4)
    # cloak
    cv.poly([(24, 25), (40, 25), (44, 48), (36, 46), (32, 50), (28, 46), (20, 48)], 'A', soft=4)
    if not back:
        cv.poly([(31, 27), (33, 27), (33, 45), (31, 45)], 'A', soft=1, flat=0)
    cv.ellipse(24, 27, 4, 3.4, 'A', shine=0.04)
    cv.ellipse(40, 27, 4, 3.4, 'A', shine=0.04)
    cv.capsule(25, 24, 39, 24, 3, 3, 'C')
    # hood, bowed slightly forward
    cv.poly([(23, 21), (32, 6), (41, 21), (38, 25), (26, 25)], 'A', soft=4)
    cv.ellipse(32, 18, 8, 7.5, 'A', shine=0.02)
    if not back:
        cv.poly([(25, 16), (39, 16), (38, 22), (26, 22)], 'D', soft=1, flat=0)
        cv.poly([(25, 13), (39, 13), (39, 16), (25, 16)], 'A', soft=1, flat=0)  # brim shadow
        n = 2 + f
        for x in range(32 - n, 32 + n):
            cv.dot(x, 19, ACCENT)
        cv.dot(31, 19, WHITE)
        if f:
            cv.dot(31, 18, ACCENT); cv.dot(32, 18, ACCENT); cv.dot(31, 20, ACCENT); cv.dot(32, 20, ACCENT)
            cv.dot(28, 19, 10); cv.dot(35, 19, 10)


# REPLIX: cold, too-perfect false savior. Perfectly symmetrical, arms held
# open like a statue, blade wings fanned like a halo, blank level gaze.
# Frame 2: the wings rise, the core flares and its eyes turn red.
def replix(cv, f, back):
    for sx in (-1, 1):
        for k, (ln, ang) in enumerate(((26, -75), (24, -48), (20, -22), (15, 2))):
            a = ang - 6 * f
            a = 180 - a if sx < 0 else a
            cv.poly(leaf(32 + sx * 6, 27, ln, 3.6, a), 'B' if k % 2 == 0 else 'A', soft=2)
    for sx in (-1, 1):
        cv.capsule(32 + sx * 4, 43, 32 + sx * 4.5, 54, 3.3, 3.0, 'A')
        cv.poly([(32 + sx * 2, 53), (32 + sx * 8, 53), (32 + sx * 8, 61), (32 + sx * 2, 61)], 'B', soft=2)
    cv.poly([(23, 26), (41, 26), (38, 45), (26, 45)], 'A', soft=4, shine=0.03)
    if not back:
        cv.poly([(27, 28), (37, 28), (32, 38)], 'B', soft=2)
        cv.ellipse(32, 32, 3 + f, 3 + f, 'C', shine=0.2 + 0.25 * f)
    cv.capsule(26, 44, 38, 44, 2.2, 2.2, 'C')
    for sx in (-1, 1):
        cv.ellipse(32 + sx * 10, 27, 4.5, 4, 'B', shine=0.06)
        cv.capsule(32 + sx * 11, 29, 32 + sx * 16, 38 - f, 2.4, 2.2, 'A')
        cv.ellipse(32 + sx * 17, 39 - f, 2.6, 2.2, 'A', shine=0.1)   # open palms
    cv.ellipse(32, 17, 9, 9, 'A', shine=0.05)
    for sx in (-1, 1):
        cv.poly([(32, 13), (32 + sx * 11, 3), (32 + sx * 4, 14)], 'B', soft=2)
    if not back:
        cv.ellipse(32, 20, 6.5, 5.5, 'D')
        cv.poly([(29, 10), (35, 10), (32, 15)], 'B', soft=1)
        cv.dot(31, 11, ACCENT); cv.dot(32, 11, ACCENT); cv.dot(31, 12, ACCENT); cv.dot(32, 12, ACCENT)
        # blank, level eyes with no shine (red in frame 2)
        col = ACCENT if f else 9
        for x0 in (28, 34):
            cv.dot(x0, 19, OUT); cv.dot(x0 + 1, 19, OUT); cv.dot(x0 + 2, 19, OUT)
            cv.dot(x0, 20, col); cv.dot(x0 + 1, 20, col); cv.dot(x0 + 2, 20, col)
        cv.dot(31, 23, 11); cv.dot(32, 23, 11); cv.dot(33, 23, 11)

DESIGNS = {
    'verdagale': (verdagale, VERDAGALE),
    'cinderfist': (cinderfist, CINDERFIST),
    'glacilance': (glacilance, GLACILANCE),
    'duskunai': (duskunai, DUSKUNAI),
    'replix': (replix, REPLIX),
}
