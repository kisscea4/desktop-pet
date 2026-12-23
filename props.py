"""고래 말고 다른 동물들의 재주와 뿌리는 것. 시간 t만 받아 그린다. 길이 단위는 도트 한 칸(c px)."""
import math
from functools import lru_cache

from PIL import Image
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage

import effects
from pets import COLORS, C, GOLD, K, PINK, RED, WHT

TRICK_SEC = {"whale": effects.JUMP_SEC, "bee": 4.3, "hamster": 4.3, "penguin": effects.JUMP_SEC, "monkey": 6, "rabbit": 4.8, "cat": 5, "squirrel": 5}
STILL = ("monkey", "rabbit", "cat", "squirrel")               # 재주를 부리는 동안 제자리에 있는 동물
DUST, SAND = (214, 196, 168), (240, 228, 206)
ORANGE, LEAF, LEAF2 = (246, 140, 50), (84, 176, 88), (46, 134, 78)
EAT = 3.5                                  # 다람쥐가 도토리를 먹기 시작하는 시각
WHEEL = 26                                 # 쳇바퀴 반지름


def ramp(t, a, b):
    return max(0, min(1, (t - a) / (b - a)))


# ── 소품 그림 ──
def _palm():
    c = C(46, 26)
    for dx, dy, col in ((-20, 6, LEAF2), (20, 6, LEAF2), (-17, -5, LEAF), (17, -5, LEAF), (-8, -11, LEAF), (9, -11, LEAF)):
        c.p([(23, 15), (23 + dx / 2, 14 + dy / 2 - 6), (23 + dx, 14 + dy), (23 + dx / 2, 14 + dy / 2 - 2)], col)
    return c.im


def _banana():
    c = C(11, 10)
    c.p([(2, 7), (6, 6), (8, 2), (9, 4), (7, 8), (4, 8)], GOLD)
    return c.im


def _bunch(n):
    c = C(16, 11)
    for i in range(n):
        c.p([(3 + i * 4, 2), (2 + i * 4, 7), (4 + i * 4, 8), (5 + i * 4, 3)], GOLD)
    return c.im


def _carrot(bites=0):
    c = C(13, 20)
    c.p([(5, 6), (2, 2), (6, 4), (6, 1), (7, 4), (10, 2), (7, 6)], LEAF)
    c.p([(3, 7), (9, 7), (6, 18)], ORANGE)
    c.l([(4, 10), (6, 10)], (214, 104, 34))
    c.l([(6, 13), (7, 13)], (214, 104, 34))
    if bites:                              # 아래부터 갉아 먹는다
        c.im.paste((0, 0, 0, 0), (0, 19 - bites * 4, 13, 20))
    return c.im


def _small_carrot():
    return _carrot().resize((8, 12), Image.Resampling.NEAREST)


def _leaf():
    c = C(13, 9)
    c.p([(5, 8), (1, 3), (5, 5), (6, 1), (7, 5), (11, 3), (7, 8)], LEAF)
    return c.im


def _seed():
    c = C(7, 9)
    c.p([(3, 1), (5, 5), (3, 7), (1, 5)], (92, 84, 92))
    c.l([(3, 3), (3, 6)], WHT)
    return c.im


def _fish():
    c = C(14, 9)
    c.p([(4, 4), (1, 1), (1, 7)], (90, 160, 220))
    c.e((3, 1, 12, 7), (120, 190, 240))
    c.r((10, 3, 10, 3), K)
    return c.im


def _honey():
    c = C(7, 9)
    c.p([(3, 1), (5, 5), (4, 7), (2, 7), (1, 5)], (250, 176, 50))
    c.r((2, 4, 2, 5), (255, 226, 140))
    return c.im


def _blossom(col=(255, 170, 200)):
    c = C(9, 9)
    for b in ((3, 0, 5, 2), (3, 6, 5, 8), (0, 3, 2, 5), (6, 3, 8, 5)):
        c.r(b, col)
    c.r((3, 3, 5, 5), GOLD)
    return c.im


def _bed():
    """벌이 올라가 자는 꽃"""
    c = C(34, 14)
    c.r((16, 7, 17, 13), LEAF, True)
    c.e((18, 9, 25, 12), LEAF)
    for x in (2, 9, 17, 24):
        c.e((x, 2, x + 8, 8), (255, 160, 196))
    c.e((9, 1, 25, 5), GOLD)
    return c.im


def _yarn(turn=0):
    c = C(15, 15)
    b = c.e((1, 1, 13, 13), (236, 96, 128))
    lines = ([(2, 5), (9, 13)], [(4, 2), (12, 10)], [(8, 1), (13, 6)]) if turn % 2 == 0 else ([(1, 9), (8, 1)], [(4, 13), (13, 4)], [(9, 13), (13, 9)])
    for q in lines:
        c.l(q, (186, 58, 94), clip=b)
    c.r((4, 3, 5, 4), (255, 176, 196), clip=b)
    return c.im


def _small_yarn():
    return _yarn().resize((9, 9), Image.Resampling.NEAREST)


def _acorn():
    c = C(9, 11)
    c.p([(2, 5), (6, 5), (6, 7), (4, 9), (2, 7)], (222, 156, 78))
    c.r((3, 6, 3, 7), (250, 206, 140))
    c.p([(1, 4), (2, 2), (6, 2), (7, 4)], (124, 76, 46))
    c.r((4, 1, 4, 1), (124, 76, 46))
    return c.im


def _maple():
    c = C(9, 9)
    c.p([(4, 1), (5, 3), (7, 3), (6, 5), (4, 7), (2, 5), (1, 3), (3, 3)], (238, 120, 52))
    return c.im


def _heart():
    c = C(9, 8)
    c.p([(4, 6), (1, 3), (1, 2), (2, 1), (4, 2), (6, 1), (7, 2), (7, 3)], (255, 96, 130))
    return c.im


def _drop():
    c = C(7, 9)
    c.p([(3, 1), (5, 5), (4, 7), (2, 7), (1, 5)], (120, 200, 250))
    c.r((2, 4, 2, 5), WHT)
    return c.im


MAKE = {"drop": _drop, "palm": _palm, "banana": _banana, "bunch3": lambda: _bunch(3), "bunch2": lambda: _bunch(2), "carrot": _carrot,
        "carrot1": lambda: _carrot(1), "carrot2": lambda: _carrot(2), "small_carrot": _small_carrot, "leaf": _leaf, "seed": _seed,
        "fish": _fish, "honey": _honey, "blossom": _blossom, "bed": _bed, "yarn0": _yarn, "yarn1": lambda: _yarn(1), "small_yarn": _small_yarn, "acorn": _acorn, "maple": _maple, "heart": _heart}
THROW = {"bee": ("honey", "blossom"), "hamster": ("seed",), "penguin": ("fish",), "monkey": ("banana",), "rabbit": ("small_carrot",), "cat": ("small_yarn",),
         "squirrel": ("acorn", "acorn", "maple")}


@lru_cache(None)
def image(name, flip=False):
    im = MAKE[name]()
    q = QImage(im.tobytes(), im.width, im.height, im.width * 4, QImage.Format.Format_RGBA8888).copy()
    return q.flipped(Qt.Orientation.Horizontal) if flip else q


def stamp(p, name, x, y, c, flip=False):
    """가운데 아래가 (x, y)에 오게 그린다."""
    q = image(name, flip)
    w, h = q.width() * c, q.height() * c
    p.drawImage(QRectF(round(x - w / 2), round(y - h), w, h), q)


# ── 말풍선 ──
# 바탕, 테두리, 안쪽 아래 무늬, 글자, 모서리에 다는 것. 고래는 몸 색을 따라간다
BUBBLES = {
    "bee": ((255, 243, 196), (150, 98, 30), (255, 208, 84), (84, 54, 24), "honey"),
    "hamster": ((255, 246, 230), (176, 112, 58), (246, 214, 170), (92, 58, 34), "seed"),
    "penguin": ((240, 248, 255), (52, 72, 124), (196, 220, 244), (34, 48, 92), "fish"),
    "monkey": ((238, 248, 222), (72, 128, 66), (194, 226, 158), (46, 78, 40), "banana"),
    "rabbit": ((255, 238, 243), (214, 104, 138), (255, 206, 220), (120, 44, 72), "small_carrot"),
    "cat": ((255, 244, 232), (200, 104, 44), (252, 208, 166), (96, 52, 24), "small_yarn"),
    "squirrel": ((246, 238, 222), (126, 78, 46), (226, 200, 162), (76, 46, 28), "acorn"),
}


def bubble_style(pet, theme, color=None):
    """theme: 고래 몸 색들(sprite.THEMES의 색 순서)"""
    if pet != "whale":
        if color not in list(COLORS[pet])[1:]:
            return BUBBLES[pet]
        _, body, light, shade = COLORS[pet][color]
        dark, icon = tuple(round(v * .55) for v in shade), BUBBLES[pet][4]
    else:
        (dark, body, light, shade), icon = (tuple(c[:3]) for c in theme[:4]), "drop"
    mix = lambda a, k: tuple(round(v + (255 - v) * k) for v in a)
    return mix(light, .72), shade, mix(light, .25), tuple(round(v * .8) for v in dark), icon


def bubble(p, x, y, w, h, tail, below, style):
    """도트 모양 말풍선. (x, y, w, h): 글자가 들어갈 상자, tail: 꼬리의 가로 위치, below: 동물 아래에 띄웠는가"""
    fill, edge, trim, _, icon = style
    u = 2
    x, y, w, h = round(x), round(y), round(w) // u * u, round(h) // u * u
    p.setPen(Qt.PenStyle.NoPen)

    def box(a, b, cw, ch, color):
        p.fillRect(QRectF(a, b, cw, ch), QColor(*color))

    # 모서리를 계단으로 깎은 상자를 테두리, 바탕 순서로 겹친다
    for grow, color in ((u, edge), (0, fill)):
        for cut, side in ((0, 3), (1, 1), (3, 0)):
            box(x - grow + side * u, y - grow + cut * u, w + 2 * grow - 2 * side * u, h + 2 * grow - 2 * cut * u, color)
    for i in range(0, w - 8 * u, u):                              # 아래쪽 물결무늬
        k = 1 if (i // u) % 6 in (0, 1, 2) else 2
        box(x + 4 * u + i, y + h - k * u, u, k * u, trim)
    tail = round(max(x + 7 * u, min(x + w - 7 * u, tail))) // u * u
    for i in range(4):                                            # 꼬리
        half = (4 - i) * u
        at = y - u - i * u if below else y + h + i * u
        box(tail - half - u, at, 2 * half + 2 * u, u, edge)
        box(tail - half, at, 2 * half, u, fill if below or i else trim)
    box(tail - u, y - 5 * u if below else y + h + 4 * u, 2 * u, u, edge)
    stamp(p, icon, x + w - 2, y + 9, u)


# ── 재주 ──
def pose(pet, t, c, room, wide):
    """(옆으로, 위로, 기울기, 자세). 옆은 바라보는 쪽이 +. room: 발에서 창 위까지, wide: 가운데에서 창 옆까지(칸)"""
    end = TRICK_SEC[pet]
    env = effects._smooth(t / .5) * effects._smooth((end - t) / .5)
    if pet == "bee":
        a = 4 * math.pi * ramp(t, .2, end - .2)
        return min(30, wide - 22) * math.sin(a) * env, (22 + 14 * math.sin(2 * a)) * env, 14 * math.cos(a) * env, ""
    if pet == "hamster":
        return 0, (4 + abs(math.sin(t * 13)) * 1.5) * env, -6 * math.sin(t * 6.5) * env, ""
    if pet == "penguin":
        lie = effects._smooth((t - .5) / .35) * effects._smooth((end - .4 - t) / .4)
        hop = 12 * math.sin(math.pi * ramp(t, .4, .95)) + 10 * math.sin(math.pi * ramp(t, end - .9, end - .3))
        return 0, hop + lie * (-1 + 2 * math.sin(t * 8)), 62 * lie, ""
    if pet == "monkey":
        q, high = t / end, trunk(room) - 29
        if q < .22:
            return 0, 0, 0, ""
        if q < .64:
            return 0, high * ramp(q, .22, .5), 0, "climb"
        down = ramp(q, .64, .78)
        return 0, high * (1 - down * down), 0, "climb" if down < 1 else "hold"
    if pet == "rabbit":
        if t < 2:
            return 0, 0, (8 * math.sin(t * 16) - 8) * ramp(t, .5, .8), "dig"
        return 0, 14 * math.sin(math.pi * ramp(t, 2, 2.6)), 0, "dig"
    if pet == "cat":
        if t < 1.9:                            # 엉덩이를 씰룩이며 노린다
            return 0, 0, 3 * math.sin(t * 18) * ramp(t, .9, 1.2), "crouch" if t > .4 else ""
        jump = ramp(t, 1.9, 2.6)
        back = effects._smooth((end - .1 - t) / .8)
        return min(18, wide - 22) * effects._smooth(jump) * back, 20 * math.sin(math.pi * jump), -14 * math.cos(math.pi * jump) * (0 < jump < 1), \
            "hug" if jump == 1 and t < end - .9 else ""
    if pet == "squirrel":
        if t < EAT + .3:
            return 0, abs(math.sin(t * 9)) * 1.5 * env, 3 * math.sin(t * 4.5) * env, "juggle" if t > .2 else ""
        return 0, 6 * math.sin(math.pi * ramp(t, 4.35, 4.8)), 0, "full" if t < end - .15 else ""
    return 0, 0, 0, ""


def acorn(i, t):
    """저글링하는 도토리 i의 자리 (옆으로, 위로). 아직 없거나 먹었으면 None"""
    start, eat = .3 + i * .36, EAT + i * .3
    if t < start or t > eat + .3:
        return None
    n, u = divmod((min(t, eat) - start) / 1.08, 1)
    side = 1 if n % 2 == 0 else -1
    dx, up = side * (-11 + 22 * u), 12 + 104 * u * (1 - u)
    k = ramp(t, eat, eat + .3)                 # 마지막에는 입으로 쏙
    return dx * (1 - k), up + (14 - up) * k + 14 * math.sin(math.pi * k)


def trunk(room):
    return max(40, min(74, int(room) - 18))


def scenery(p, pet, t, x, foot, c, d, back, room, wide):
    """재주에 쓰는 소품. back이면 동물 뒤, 아니면 앞. (x, foot): 발밑 가운데, d: 바라보는 쪽"""
    p.setPen(Qt.PenStyle.NoPen)
    end = TRICK_SEC[pet]
    if pet == "bee" and back:                                     # 날아간 자리에 남는 꽃가루
        for i in range(1, 16):
            s = t - i * .07
            if s > .2:
                dx, up, _, _ = pose(pet, s, c, room, wide)
                effects._cell(p, x + dx * d * c, foot - (up + 18) * c, c * (1.6 if i < 6 else 1), GOLD if i % 2 else (255, 236, 160))
    elif pet == "hamster":
        r = WHEEL * effects._smooth(t / .4) * effects._smooth((end - t) / .4)
        if r < 2:
            return
        cy, turn = foot - (r + 1) * c, t * 5 * d
        if back:
            for k in range(6):
                a = turn + k * math.pi / 3
                for j in range(2, int(r)):
                    effects._cell(p, x + math.cos(a) * j * c, cy + math.sin(a) * j * c, c, (186, 196, 214))
        for i in range(int(r * 7)):
            a = i / (r * 7) * 2 * math.pi
            mark = int((a - turn) / (2 * math.pi) * 24) % 2
            for j, col in ((r, K), (r - 1, (240, 120, 130) if mark else (255, 236, 200))) if not back else ((r - 2, K),):
                effects._cell(p, x + math.cos(a) * j * c, cy + math.sin(a) * j * c, c, col)
    elif pet == "penguin":
        half = min(int(wide) - 1, 40)
        effects.waves(p, t, x, foot, half, c, (120, 200, 250), (205, 238, 255), (86, 170, 236), d, back)
        if not back:
            for at in (.95, end - .5):
                if t > at:
                    effects._drops(p, effects.SPLASH, t - at, x, foot - 3 * c, c, (120, 200, 250), (205, 238, 255), foot)
    elif pet == "monkey" and back:
        q, tx = t / end, x + 16 * d * c
        tall = trunk(room) * (effects._smooth(ramp(q, .02, .18)) - effects._smooth(ramp(q, .88, .99)))
        if tall < 3:
            return
        p.fillRect(QRectF(round(tx - 3.5 * c), round(foot - tall * c), round(7 * c), round(tall * c)), QColor(*K))
        p.fillRect(QRectF(round(tx - 2.5 * c), round(foot - tall * c), round(5 * c), round(tall * c)), QColor(176, 122, 74))
        for y in range(2, int(tall), 5):
            p.fillRect(QRectF(round(tx - 2.5 * c), round(foot - y * c), round(5 * c), round(c)), QColor(140, 92, 56))
        if tall > 16:
            stamp(p, "palm", tx, foot - (tall - 11) * c, c)
            stamp(p, "bunch3" if q < .56 else "bunch2", tx, foot - (tall - 9) * c, c)
    elif pet == "monkey" and .56 < t / end < .78:
        up = pose(pet, t, c, room, wide)[1]
        stamp(p, "banana", x + 15 * d * c, foot - (up + 11) * c, c, d < 0)
    elif pet == "rabbit" and not back:
        hx = x + 17 * d * c
        if t < 2:
            p.save()
            p.setClipRect(QRectF(0, 0, 9999, foot))
            pull = ramp(t, 1.2, 2) * 6 + math.sin(t * 16) * ramp(t, .6, .8)
            stamp(p, "leaf" if pull < 1.5 else "carrot", hx, foot + (9 * (1 - ramp(t, 0, .5)) if pull < 1.5 else 13 - pull) * c, c)
            p.restore()
            return
        effects._drops(p, effects.SPLASH, t - 2, hx, foot - c, c, DUST, (170, 130, 96), foot)
        if t < 4.3:
            k = ramp(t, 2, 2.6)
            up = pose(pet, t, c, room, wide)[1]
            name = "carrot" if t < 3.2 else "carrot1" if t < 3.75 else "carrot2"
            stamp(p, name, hx + (x - hx) * k, foot - (34 * k + up + 10 * math.sin(math.pi * k)) * c, c)

    elif pet == "cat" and not back:
        reach = min(18, wide - 22)
        if t < 2.5:                            # 실뭉치가 굴러 와서 앞에 멈춘다
            far = reach + 14 * (1 - effects._smooth(t / 1.1))
            stamp(p, f"yarn{int(far) // 3 % 2}", x + far * d * c, foot - 5 * math.sin(math.pi * ramp(t, 0, .5)) * c, c, d < 0)
        elif t < end - .9:                     # 끌어안고 뒹군다
            dx = pose(pet, t, c, room, wide)[0]
            stamp(p, f"yarn{int(t * 5) % 2}", x + dx * d * c, foot, c, d < 0)
        else:                                  # 톡 차서 보낸다
            k = ramp(t, end - .9, end - .1)
            p.setOpacity(1 - k)
            stamp(p, f"yarn{int(k * 8) % 2}", x + (reach + 16 * k) * d * c, foot - 8 * math.sin(math.pi * k) * c, c, d < 0)
            p.setOpacity(1)
        effects._drops(p, effects.SPLASH, t - 2.6, x + reach * d * c, foot - c, c, DUST, (236, 96, 128), foot)

    elif pet == "squirrel" and not back:
        for i in range(3):
            at = acorn(i, t)
            if at:
                stamp(p, "acorn", x + at[0] * d * c, foot - at[1] * c, c, i % 2 == 1)


def throw(p, pet, t, x, y, c, floor):
    """다 했을 때 좋아하는 것을 위로 뿌린다."""
    kinds = THROW[pet]
    for i in range(16):
        start, vx, vy, _ = effects.DROPS[i * 7]
        a = t - i * .11
        if a < 0:
            continue
        py = y - (vy * .92 * a - effects.GRAVITY * a * a / 2) * c
        if py < floor:
            stamp(p, kinds[i % len(kinds)], x + vx * 1.6 * a * c, py, c, vx < 0)


def hearts(p, t, x, y, c):
    """쓰다듬으면 떠오르는 하트."""
    for i, dx in enumerate((-9, 8, 0)):
        a = t - i * .18
        if 0 < a < 1.1:
            p.setOpacity(min(1, (1.1 - a) * 3))
            stamp(p, "heart", x + (dx + 2 * math.sin(a * 7)) * c, y - a * 16 * c, c)
    p.setOpacity(1)
