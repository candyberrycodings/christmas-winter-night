"""
Winter Night - Luxury Christmas Scene (Python + pygame)

Fitur:
  - Pohon Natal mewah: garland emas, bola hias, lampu berkelap-kelip, bintang di puncak
  - Kembang api (bola, cincin, willow, hati) - klik mouse untuk meluncurkan sendiri
  - Santa Claus naik kereta salju ditarik rusa (hidung merah menyala)
  - Salju turun, bulan, bintang berkelip, hutan pinus, hadiah-hadiah
  - Tulisan ucapan di bagian tengah bawah

Cara menjalankan:
  pip install pygame
  python christmas_winter_night.py

Kontrol:  ESC / Q = keluar   |   F = layar penuh   |   Klik = kembang api
"""

import math
import random
import sys

import pygame

W, H = 1280, 720
FPS = 60
CX = W // 2
GROUND_Y = 590
MESSAGE = ("May your home be filled with soft music, "
           "warm memories, and the glow of the season")

pygame.init()
try:
    screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
except pygame.error:
    screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Winter Night")
clock = pygame.time.Clock()
rng = random.Random(11)  # untuk elemen statis (hasil selalu sama)

# --------------------------------------------------------------------------
# Helper
# --------------------------------------------------------------------------


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_col(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def scale_col(c, f):
    f = max(0.0, min(1.0, f))
    return (int(c[0] * f), int(c[1] * f), int(c[2] * f))


def darker(c, f=0.7):
    return (int(c[0] * f), int(c[1] * f), int(c[2] * f))


_glow_cache = {}


def glow_sprite(color, radius, level):
    key = (color, radius, level)
    s = _glow_cache.get(key)
    if s is None:
        s = pygame.Surface((radius * 2, radius * 2))
        s.fill((0, 0, 0))
        k = (level + 1) / 8.0
        for r in range(radius, 0, -1):
            f = (1 - r / radius) ** 2 * k
            pygame.draw.circle(
                s, (int(color[0] * f), int(color[1] * f), int(color[2] * f)),
                (radius, radius), r)
        _glow_cache[key] = s
    return s


def add_glow(surf, color, pos, radius, level=7):
    level = max(0, min(7, int(level)))
    surf.blit(glow_sprite(color, radius, level),
              (int(pos[0]) - radius, int(pos[1]) - radius),
              special_flags=pygame.BLEND_RGB_ADD)


def star_points(cx, cy, R, r, rot=-math.pi / 2, n=5):
    pts = []
    for i in range(n * 2):
        ang = rot + i * math.pi / n
        rad = R if i % 2 == 0 else r
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    return pts


# --------------------------------------------------------------------------
# Latar belakang (langit, bulan, hutan, tanah salju)
# --------------------------------------------------------------------------


def hill_y(x):
    return GROUND_Y + 8 * math.sin(x / 140.0) + 6 * math.sin(x / 53.0 + 1)


def build_background():
    bg = pygame.Surface((W, H))
    top, mid, hor = (4, 7, 26), (16, 30, 76), (56, 82, 138)
    sky_h = GROUND_Y + 40
    for y in range(sky_h):
        t = y / sky_h
        c = lerp_col(top, mid, t / 0.6) if t < 0.6 else lerp_col(mid, hor, (t - 0.6) / 0.4)
        pygame.draw.line(bg, c, (0, y), (W, y))

    # bulan + cahaya
    mx, my = 1085, 135
    bg.blit(glow_sprite((110, 120, 160), 170, 6), (mx - 170, my - 170),
            special_flags=pygame.BLEND_RGB_ADD)
    pygame.draw.circle(bg, (238, 236, 214), (mx, my), 46)
    for dx, dy, r in ((-14, -10, 9), (12, 8, 12), (-4, 20, 6), (18, -18, 5), (-22, 12, 5)):
        pygame.draw.circle(bg, (212, 210, 188), (mx + dx, my + dy), r)

    # hutan pinus (dua lapis)
    layers = [((22, 38, 82), GROUND_Y - 5, 60, 120, 26),
              ((12, 24, 58), GROUND_Y + 10, 70, 150, 34)]
    for col, base, hmin, hmax, step in layers:
        x = -20
        while x < W + 40:
            h = rng.randint(hmin, hmax)
            w = rng.randint(step, step + 22)
            pygame.draw.polygon(bg, col, [(x, base), (x + w // 2, base - h), (x + w, base)])
            x += rng.randint(step // 2, step)

    # tanah bersalju (gradasi + masker bukit)
    ground = pygame.Surface((W, H))
    for y in range(GROUND_Y - 30, H):
        t = (y - (GROUND_Y - 30)) / (H - GROUND_Y + 30)
        pygame.draw.line(ground, lerp_col((196, 212, 240), (44, 62, 118), t ** 0.8), (0, y), (W, y))
    ground = ground.convert_alpha()
    mask = pygame.Surface((W, H), pygame.SRCALPHA)
    poly = [(x, hill_y(x)) for x in range(0, W + 1, 8)] + [(W, H), (0, H)]
    pygame.draw.polygon(mask, (255, 255, 255, 255), poly)
    ground.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    bg.blit(ground, (0, 0))
    # garis cahaya tipis di puncak bukit
    pygame.draw.lines(bg, (225, 235, 255), False, [(x, hill_y(x)) for x in range(0, W + 1, 8)], 2)
    return bg


def build_vignette():
    sw, sh = 64, 36
    small = pygame.Surface((sw, sh), pygame.SRCALPHA)
    for yy in range(sh):
        for xx in range(sw):
            dx = (xx / (sw - 1) - 0.5) * 2
            dy = (yy / (sh - 1) - 0.5) * 2
            d = math.sqrt(dx * dx + dy * dy)
            a = int(min(1.0, max(0.0, (d - 0.6) / 0.8)) ** 1.5 * 170)
            small.set_at((xx, yy), (0, 0, 12, a))
    return pygame.transform.smoothscale(small, (W, H))


# --------------------------------------------------------------------------
# Pohon Natal
# --------------------------------------------------------------------------

TIERS = [(170, 330, 105), (250, 410, 145), (330, 490, 185), (410, 575, 225)]
TREE_TOP = TIERS[0][0]


def draw_bauble(s, x, y, r, col):
    pygame.draw.circle(s, darker(col, 0.55), (x + 1, y + 1), r)
    pygame.draw.circle(s, col, (x, y), r)
    pygame.draw.circle(s, lerp_col(col, (255, 255, 255), 0.35), (x - r // 4, y - r // 4), max(3, r - 4))
    pygame.draw.circle(s, col, (x + r // 5, y + r // 5), max(3, r - 5))
    pygame.draw.circle(s, (255, 255, 255), (x - r // 3, y - r // 3), max(2, r // 4))
    pygame.draw.rect(s, (235, 190, 70), (x - 3, y - r - 4, 6, 5))


def build_tree():
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    # batang
    pygame.draw.rect(s, (78, 48, 26), (CX - 24, 560, 48, 50))
    pygame.draw.rect(s, (112, 72, 40), (CX - 24, 560, 18, 50))

    for top, bot, hw in reversed(TIERS):
        pygame.draw.polygon(s, (12, 70, 42), [(CX, top), (CX + hw, bot), (CX - hw, bot)])
        pygame.draw.polygon(s, (20, 100, 58), [(CX, top), (CX, bot), (CX - hw, bot)])
        for i in range(-hw, hw + 1, 24):
            pygame.draw.circle(s, (20, 100, 58) if i < 0 else (12, 70, 42), (CX + i, bot - 4), 17)
        for _ in range(int(hw * 5)):
            y = rng.uniform(top + 8, bot - 4)
            half = max(6, hw * (y - top) / (bot - top) - 4)
            x = CX + rng.uniform(-half, half)
            side = 1 if x > CX else -1
            lit = 1 - (x - (CX - hw)) / (2 * hw)
            col = lerp_col((10, 60, 36), (60, 175, 100), lit * 0.9 + rng.uniform(-0.25, 0.25))
            pygame.draw.line(s, col, (x, y), (x + side * rng.uniform(3, 8), y + rng.uniform(3, 7)), 2)
        for _ in range(9):  # tumpukan salju di ranting
            t = rng.uniform(0.2, 0.95)
            sd = rng.choice((-1, 1))
            pygame.draw.circle(s, (232, 242, 255), (int(CX + sd * hw * t * 0.97), int(top + (bot - top) * t)),
                               rng.randint(3, 6))

    lights = []
    light_cols = [(255, 214, 140), (255, 214, 140), (255, 80, 80), (120, 170, 255), (130, 255, 160)]
    for top, bot, hw in TIERS:
        for frac, sag in ((0.50, 18), (0.80, 22)):
            y0 = top + (bot - top) * frac
            halfw = hw * frac - 8
            N = 36
            pts = [(CX - halfw + (i / N) * 2 * halfw, y0 + sag * math.sin(math.pi * i / N)) for i in range(N + 1)]
            pygame.draw.lines(s, (150, 110, 30), False, pts, 6)
            pygame.draw.lines(s, (235, 195, 80), False, pts, 4)
            pygame.draw.lines(s, (255, 240, 170), False, [(x, y - 1) for x, y in pts], 1)
            for i in range(1, N, 3):
                x, y = pts[i]
                pygame.draw.circle(s, (255, 215, 90) if (i // 3) % 2 else (205, 30, 45), (int(x), int(y) + 1), 4)
            for i in range(2, N, 3):
                x, y = pts[i]
                lights.append((x, y + 7, rng.choice(light_cols), rng.uniform(0, 6.28), rng.uniform(1.5, 3.5)))

    orns = []
    bcols = [(200, 20, 45), (235, 190, 70), (45, 80, 190), (205, 215, 230), (150, 15, 60), (235, 190, 70)]
    for ti, (top, bot, hw) in enumerate(TIERS):
        for _ in range(4 + ti * 2):
            y = rng.uniform(top + (bot - top) * 0.3, bot - 18)
            half = max(8, hw * (y - top) / (bot - top) - 18)
            x = CX + rng.uniform(-half, half)
            r = rng.randint(8, 12)
            draw_bauble(s, int(x), int(y), r, rng.choice(bcols))
            orns.append((x - r * 0.3, y - r * 0.3, rng.uniform(0, 6.28)))
    return s, lights, orns


def draw_gift(s, x, y, w, h, body, rib):
    dark = darker(body, 0.7)
    pygame.draw.rect(s, body, (x, y, w, h), border_radius=3)
    pygame.draw.rect(s, dark, (x + int(w * 0.72), y, w - int(w * 0.72), h), border_radius=3)
    pygame.draw.rect(s, lerp_col(body, (255, 255, 255), 0.12), (x - 3, y, w + 6, max(8, h // 4)), border_radius=3)
    cx = x + w // 2
    pygame.draw.rect(s, rib, (cx - 5, y, 10, h))
    pygame.draw.rect(s, lerp_col(rib, (255, 255, 255), 0.4), (cx - 5, y, 3, h))
    for sign in (-1, 1):
        r = pygame.Rect(cx + sign * 12 - 10, y - 15, 20, 14)
        pygame.draw.ellipse(s, rib, r)
        pygame.draw.ellipse(s, darker(rib, 0.65), r, 2)
    pygame.draw.circle(s, rib, (cx, y - 5), 5)


def build_gifts():
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (170, 188, 225), (CX - 270, 592, 540, 44))
    pygame.draw.ellipse(s, (214, 226, 248), (CX - 250, 588, 500, 36))
    gold, silver = (235, 190, 70), (215, 222, 235)
    red, blue, white = (178, 25, 40), (35, 60, 150), (238, 238, 246)
    # kiri
    draw_gift(s, 330, 562, 95, 66, red, gold)
    draw_gift(s, 346, 520, 60, 42, white, red)
    draw_gift(s, 428, 588, 70, 44, blue, silver)
    draw_gift(s, 290, 602, 58, 38, gold, red)
    # kanan
    draw_gift(s, 855, 566, 92, 62, blue, gold)
    draw_gift(s, 872, 524, 56, 42, gold, red)
    draw_gift(s, 785, 590, 66, 42, red, silver)
    draw_gift(s, 950, 596, 70, 42, white, red)
    return s


def draw_topper(t):
    pos = (CX, TREE_TOP - 6)
    pulse = 0.5 + 0.5 * math.sin(t * 2.2)
    add_glow(screen, (255, 210, 90), pos, 100, 4 + 3 * pulse)
    for i in range(8):
        ang = t * 0.45 + i * math.pi / 4
        L = 52 + 16 * math.sin(t * 3 + i * 1.3)
        end = (pos[0] + math.cos(ang) * L, pos[1] + math.sin(ang) * L)
        pygame.draw.line(screen, (255, 232, 160), pos, end, 1)
    pygame.draw.polygon(screen, (235, 180, 50), star_points(pos[0], pos[1], 24, 10))
    pygame.draw.polygon(screen, (255, 222, 100), star_points(pos[0], pos[1], 20, 8))
    pygame.draw.polygon(screen, (255, 248, 200), star_points(pos[0], pos[1], 12, 5))


# --------------------------------------------------------------------------
# Kembang api
# --------------------------------------------------------------------------

PALETTE = [(255, 205, 80), (255, 80, 90), (90, 220, 255), (255, 100, 225),
           (130, 255, 150), (255, 255, 255), (255, 150, 50), (170, 140, 255)]


class P:
    __slots__ = ("x", "y", "vx", "vy", "life", "max", "col", "drag", "g", "trail")

    def __init__(self, x, y, ang, sp, life, col, drag, g):
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(ang) * sp, math.sin(ang) * sp
        self.life = self.max = life
        self.col, self.drag, self.g = col, drag, g
        self.trail = []


class Firework:
    G = 280.0

    def __init__(self, x=None, ty=None):
        self.x = float(x if x is not None else random.randint(100, W - 100))
        self.y = float(GROUND_Y)
        self.ty = ty if ty is not None else random.randint(70, 290)
        d = max(80.0, self.y - self.ty)
        self.vy = -math.sqrt(2 * self.G * d)
        self.vx = random.uniform(-15, 15)
        self.color = random.choice(PALETTE)
        self.kind = random.choice(("sphere", "ring", "willow", "double", "heart"))
        self.exploded = False
        self.parts = []
        self.trail = []
        self.flash = 0.0
        self.ex = self.ey = 0

    def explode(self):
        self.exploded = True
        self.flash = 0.45
        self.ex, self.ey = self.x, self.y
        c, x, y = self.color, self.x, self.y
        add = self.parts.append
        if self.kind == "sphere":
            for _ in range(110):
                sp = random.uniform(200, 270) if random.random() < 0.7 else random.uniform(60, 200)
                add(P(x, y, random.uniform(0, 6.283), sp, random.uniform(1.2, 1.9), c, 1.6, 60))
        elif self.kind == "ring":
            for i in range(64):
                add(P(x, y, i / 64 * 6.283, 230, 1.5, c, 1.6, 40))
            for _ in range(24):
                add(P(x, y, random.uniform(0, 6.283), random.uniform(20, 90), 1.2, (255, 255, 255), 1.8, 30))
        elif self.kind == "willow":
            c = (255, 190, 80)
            for _ in range(90):
                add(P(x, y, random.uniform(0, 6.283), random.uniform(60, 210), random.uniform(2.6, 3.4), c, 1.1, 70))
        elif self.kind == "double":
            c2 = random.choice(PALETTE)
            for _ in range(70):
                add(P(x, y, random.uniform(0, 6.283), random.uniform(220, 270), 1.7, c, 1.6, 50))
            for _ in range(50):
                add(P(x, y, random.uniform(0, 6.283), random.uniform(80, 150), 1.5, c2, 1.6, 50))
        else:  # heart
            c = (255, 70, 110)
            for i in range(90):
                a = i / 90 * 6.283
                hx = 16 * math.sin(a) ** 3
                hy = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
                p = P(x, y, 0, 0, 1.9, c, 1.4, 30)
                p.vx, p.vy = hx * 13, hy * 13
                add(p)
        self.color = c

    def update(self, dt):
        if not self.exploded:
            self.trail.append((self.x, self.y))
            self.trail = self.trail[-10:]
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.vy += self.G * dt
            if self.vy >= -15:
                self.explode()
            return
        self.flash = max(0.0, self.flash - dt)
        for p in self.parts:
            damp = math.exp(-p.drag * dt)
            p.vx *= damp
            p.vy = p.vy * damp + p.g * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.life -= dt
            p.trail.append((p.x, p.y))
            if len(p.trail) > 5:
                p.trail.pop(0)
        self.parts = [p for p in self.parts if p.life > 0]

    @property
    def dead(self):
        return self.exploded and not self.parts and self.flash <= 0

    def draw(self, surf):
        if not self.exploded:
            n = len(self.trail)
            for j in range(1, n):
                pygame.draw.line(surf, scale_col((255, 220, 150), j / n),
                                 self.trail[j - 1], self.trail[j], 2)
            add_glow(surf, (255, 220, 150), (self.x, self.y), 9, 7)
            return
        if self.flash > 0:
            f = self.flash / 0.45
            add_glow(surf, self.color, (self.ex, self.ey), 170, 1 + 4 * f)
        for p in self.parts:
            f = p.life / p.max
            if f < 0.3 and random.random() < 0.3:
                continue
            tr = p.trail
            n = len(tr)
            for j in range(1, n):
                pygame.draw.line(surf, scale_col(p.col, f * j / n * 0.8),
                                 (int(tr[j - 1][0]), int(tr[j - 1][1])),
                                 (int(tr[j][0]), int(tr[j][1])), 2)
            add_glow(surf, p.col, (p.x, p.y), 7, f * 7)


# --------------------------------------------------------------------------
# Santa + kereta rusa
# --------------------------------------------------------------------------

SL_SCALE = 0.8


def draw_reindeer(s, x, y, frame):
    brown, dark = (124, 80, 46), (86, 54, 30)
    la = 9 if frame == 0 else -9
    for dx, off in ((-24, la), (20, -la)):
        pygame.draw.line(s, dark, (x + dx, y + 10), (x + dx + off, y + 34), 5)
    pygame.draw.polygon(s, dark, [(x - 32, y - 6), (x - 44, y - 14), (x - 38, y + 2)])  # ekor
    pygame.draw.ellipse(s, brown, (x - 34, y - 14, 68, 30))
    pygame.draw.polygon(s, brown, [(x + 16, y - 8), (x + 34, y - 34), (x + 44, y - 28), (x + 30, y + 6)])
    pygame.draw.ellipse(s, brown, (x + 30, y - 42, 26, 17))
    pygame.draw.ellipse(s, (235, 215, 190), (x + 40, y - 30, 14, 8))
    pygame.draw.polygon(s, dark, [(x + 34, y - 42), (x + 30, y - 52), (x + 42, y - 44)])  # telinga
    for pts in (((x + 40, y - 42), (x + 34, y - 62), (x + 28, y - 74)),
                ((x + 36, y - 56), (x + 46, y - 66)),
                ((x + 46, y - 41), (x + 54, y - 60), (x + 58, y - 72)),
                ((x + 52, y - 55), (x + 62, y - 62))):
        pygame.draw.lines(s, (205, 175, 125), False, pts, 3)
    pygame.draw.circle(s, (230, 40, 40), (x + 56, y - 33), 4)  # hidung merah
    pygame.draw.circle(s, (20, 20, 20), (x + 48, y - 36), 2)
    pygame.draw.line(s, (200, 30, 40), (x + 22, y - 12), (x + 36, y - 22), 4)  # kalung
    pygame.draw.circle(s, (240, 200, 70), (x + 29, y - 14), 4)
    for dx, off in ((-18, -la), (26, la)):
        pygame.draw.line(s, brown, (x + dx, y + 10), (x + dx + off, y + 34), 5)


def make_sleigh(frame):
    s = pygame.Surface((500, 180), pygame.SRCALPHA)
    gold, red = (235, 190, 70), (192, 28, 40)
    pygame.draw.line(s, gold, (262, 95), (305, 92), 2)
    pygame.draw.line(s, gold, (369, 95), (401, 90), 2)
    draw_reindeer(s, 335, 100, frame)
    draw_reindeer(s, 435, 95, 1 - frame)
    pygame.draw.line(s, (120, 80, 40), (207, 44), (352, 72), 1)  # tali kekang

    # Santa
    pygame.draw.ellipse(s, (212, 30, 42), (150, 50, 46, 44))
    pygame.draw.line(s, (212, 30, 42), (190, 60), (206, 44), 7)
    pygame.draw.circle(s, (250, 250, 250), (207, 42), 5)
    pygame.draw.ellipse(s, (250, 250, 250), (161, 38, 24, 26))
    pygame.draw.circle(s, (246, 205, 175), (173, 37), 8)
    pygame.draw.ellipse(s, (250, 250, 250), (164, 38, 18, 7))
    pygame.draw.circle(s, (30, 30, 40), (170, 35), 1)
    pygame.draw.circle(s, (30, 30, 40), (176, 35), 1)
    pygame.draw.circle(s, (235, 150, 150), (173, 38), 2)
    pygame.draw.polygon(s, (212, 30, 42), [(163, 31), (183, 31), (192, 14)])
    pygame.draw.rect(s, (250, 250, 250), (162, 29, 22, 5), border_radius=2)
    pygame.draw.circle(s, (250, 250, 250), (192, 14), 5)

    # karung hadiah + hadiah
    pygame.draw.circle(s, (168, 118, 68), (52, 62), 22)
    pygame.draw.circle(s, (130, 88, 48), (52, 62), 22, 2)
    pygame.draw.rect(s, (200, 30, 45), (44, 38, 16, 6))
    pygame.draw.rect(s, (30, 120, 70), (80, 64, 30, 20))
    pygame.draw.rect(s, gold, (92, 64, 6, 20))
    pygame.draw.rect(s, (40, 70, 170), (112, 70, 24, 14))
    pygame.draw.rect(s, (230, 230, 240), (120, 70, 5, 14))

    # badan kereta
    pygame.draw.polygon(s, red, [(28, 80), (252, 80), (264, 90), (238, 128), (60, 128), (34, 110)])
    pygame.draw.polygon(s, red, [(28, 80), (20, 54), (46, 54), (50, 80)])
    pygame.draw.lines(s, gold, False, [(28, 80), (252, 80), (264, 90)], 4)
    pygame.draw.line(s, gold, (60, 128), (238, 128), 3)
    pygame.draw.line(s, gold, (45, 104), (240, 104), 2)
    pygame.draw.lines(s, gold, False, [(20, 54), (46, 54)], 3)
    # ski
    pygame.draw.line(s, gold, (60, 140), (60, 128), 3)
    pygame.draw.line(s, gold, (190, 140), (190, 128), 3)
    pygame.draw.lines(s, gold, False, [(14, 132), (22, 142), (244, 142), (262, 132), (268, 116)], 4)

    return pygame.transform.smoothscale(s, (int(500 * SL_SCALE), int(180 * SL_SCALE)))


NOSES = [(391, 67), (491, 62)]  # posisi hidung rusa di surface asli


# --------------------------------------------------------------------------
# Banner teks
# --------------------------------------------------------------------------


def build_banner():
    font = None
    for size in (32, 30, 28, 26, 24, 22, 20):
        font = pygame.font.SysFont("georgia,palatinolinotype,timesnewroman,dejavuserif,serif", size, italic=True)
        if font.size(MESSAGE)[0] <= W - 220:
            break
    text = font.render(MESSAGE, True, (255, 228, 155))
    shadow = font.render(MESSAGE, True, (50, 30, 0))
    tw, th = text.get_size()
    bw, bh = tw + 90, th + 26
    b = pygame.Surface((bw, bh), pygame.SRCALPHA)
    pygame.draw.rect(b, (8, 12, 38, 175), (0, 0, bw, bh), border_radius=bh // 2)
    pygame.draw.rect(b, (225, 185, 75, 220), (0, 0, bw, bh), width=2, border_radius=bh // 2)
    b.blit(shadow, (45 + 2, 13 + 2))
    b.blit(text, (45, 13))
    for sx in (24, bw - 24):
        pygame.draw.polygon(b, (255, 215, 90), star_points(sx, bh // 2, 8, 3.5))
    return b


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------


def main(max_frames=None):
    bg = build_background()
    vignette = build_vignette()
    tree, lights, orns = build_tree()
    gifts = build_gifts()
    banner = build_banner()
    brect = banner.get_rect(center=(CX, H - 42))
    sleighs = [make_sleigh(0), make_sleigh(1)]

    stars = [(rng.randint(0, W), rng.randint(0, GROUND_Y - 200), rng.uniform(0, 6.28),
              rng.uniform(1, 3), rng.choice((1, 1, 2, 2, 3))) for _ in range(170)]
    glints = [(rng.randint(0, W), rng.randint(GROUND_Y + 20, H - 80), rng.uniform(0, 6.28)) for _ in range(40)]
    snow = [[random.uniform(0, W), random.uniform(0, H), random.choice((1, 2, 2, 3)),
             random.uniform(0, 6.28)] for _ in range(260)]

    fireworks, magic = [], []
    next_fw = 0.6
    t = 0.0
    frames = 0

    while True:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        t += dt
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_ESCAPE, pygame.K_q):
                    return
                if e.key in (pygame.K_f, pygame.K_F11):
                    pygame.display.toggle_fullscreen()
            if e.type == pygame.MOUSEBUTTONDOWN:
                fireworks.append(Firework(e.pos[0], min(e.pos[1], 400)))

        # --- update
        next_fw -= dt
        if next_fw <= 0 and len(fireworks) < 6:
            fireworks.append(Firework())
            next_fw = random.uniform(0.5, 1.4)
        for f in fireworks:
            f.update(dt)
        fireworks = [f for f in fireworks if not f.dead]

        for s in snow:
            s[1] += (28 + s[2] * 30) * dt
            s[0] += (math.sin(t * 0.8 + s[3]) * 20 + 12) * dt
            if s[1] > H:
                s[1], s[0] = -5, random.uniform(-40, W)
            if s[0] > W + 5:
                s[0] = -5

        # --- draw
        screen.blit(bg, (0, 0))
        for x, y, ph, sp, sz in stars:
            b = 0.5 + 0.5 * math.sin(t * sp + ph)
            c = int(110 + 145 * b)
            screen.fill((c, c, min(255, c + 20)), (x, y, sz, sz))

        for f in fireworks:
            f.draw(screen)

        # Santa
        cyc = t % 26.0
        if cyc < 19.0:
            u = cyc / 19.0
            sx = -420 + u * (W + 840)
            sy = 80 + 35 * math.sin(u * math.pi * 3) + 10 * math.sin(t * 4)
            screen.blit(sleighs[int(t * 6) % 2], (sx, sy))
            for nx, ny in NOSES:
                add_glow(screen, (255, 40, 40), (sx + nx * SL_SCALE, sy + ny * SL_SCALE), 22,
                         5 + 2 * math.sin(t * 8))
            for _ in range(2):
                magic.append([sx + random.uniform(10, 60), sy + random.uniform(95, 118), 0.0,
                              random.uniform(0.8, 1.6), random.choice(((255, 215, 90), (255, 255, 255)))])
        for m in magic:
            m[2] += dt
            m[1] += 12 * dt
            f = 1 - m[2] / m[3]
            if f > 0:
                add_glow(screen, m[4], (m[0], m[1]), 7, f * 7)
        magic = [m for m in magic if m[2] < m[3]][-300:]

        # pohon
        screen.blit(tree, (0, 0))
        for x, y, ph in orns:
            sv = math.sin(t * 1.3 + ph)
            if sv > 0.9:
                k = (sv - 0.9) / 0.1
                L = int(4 + 10 * k)
                pygame.draw.line(screen, (255, 255, 255), (x - L, y), (x + L, y), 1)
                pygame.draw.line(screen, (255, 255, 255), (x, y - L), (x, y + L), 1)
                add_glow(screen, (255, 240, 200), (x, y), 14, 4 * k + 2)
        for x, y, col, ph, sp in lights:
            lv = 3.5 + 3.5 * math.sin(t * sp + ph)
            add_glow(screen, col, (x, y), 13, lv)
            pygame.draw.circle(screen, lerp_col(col, (255, 255, 255), 0.6), (int(x), int(y)), 2)
        draw_topper(t)
        screen.blit(gifts, (0, 0))

        for x, y, ph in glints:
            sv = math.sin(t * 2 + ph)
            if sv > 0.8:
                c = int(255 * (sv - 0.8) / 0.2)
                col = (c, c, c)
                pygame.draw.line(screen, col, (x - 4, y), (x + 4, y), 1)
                pygame.draw.line(screen, col, (x, y - 4), (x, y + 4), 1)

        for x, y, r, _ in snow:
            if r == 1:
                screen.fill((190, 205, 235), (int(x), int(y), 2, 2))
            elif r == 2:
                pygame.draw.circle(screen, (225, 235, 252), (int(x), int(y)), 2)
            else:
                pygame.draw.circle(screen, (255, 255, 255), (int(x), int(y)), 3)

        screen.blit(vignette, (0, 0))

        # teks ucapan (fade in)
        alpha = max(0.0, min(1.0, (t - 1.0) / 3.0))
        if alpha > 0:
            banner.set_alpha(int(255 * alpha * (0.93 + 0.07 * math.sin(t * 2))))
            screen.blit(banner, brect)

        pygame.display.flip()
        frames += 1
        if max_frames and frames >= max_frames:
            return


if __name__ == "__main__":
    main()
    pygame.quit()
    sys.exit()