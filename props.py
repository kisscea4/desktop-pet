"""고래 말고 다른 동물들의 재주와 뿌리는 것. 시간 t만 받아 그린다. 길이 단위는 도트 한 칸(c px)."""
import math
from functools import lru_cache

from PIL import Image
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter

import effects
import pets
from pets import is_traced, COLORS, C, GOLD, K, PINK, RED, WHT

TRICK_SEC = {"whale": effects.JUMP_SEC, "bee": 4.3, "hamster": 4.3, "penguin": effects.JUMP_SEC, "monkey": 6, "rabbit": 4.8, "cat": 5, "squirrel": 5}
GLIDER = is_traced("squirrel")               # 따온 하늘다람쥐는 저글링 대신 활공한다
CLIMBER = is_traced("cat")                     # 따온 고양이는 실뭉치 대신 담장에 오른다
if CLIMBER:
    TRICK_SEC["cat"] = 7.1
MOONER = is_traced("rabbit")                   # 따온 토끼는 당근 뽑기 대신 달나라에 다녀온다
if MOONER:
    TRICK_SEC["rabbit"] = 7.2
if is_traced("squirrel"):
    TRICK_SEC["squirrel"] = 6.8
SLIDER = is_traced("penguin")                  # 따온 펭귄은 파도 대신 빙판에서 넘어진다
if SLIDER:
    TRICK_SEC["penguin"] = 8.2
RUNNER = is_traced("hamster")                  # 따온 햄스터는 받침대가 있는 쳇바퀴에서 옆모습으로 달린다
if RUNNER:
    TRICK_SEC["hamster"] = 7
RIDER = is_traced("capybara")                  # 카피바라는 거북이를 타고 다녀온다
if RIDER:
    TRICK_SEC["capybara"] = 10.4
STILL = (("capybara",) if RIDER else ()) + (("penguin",) if SLIDER else ()) + (("hamster",) if RUNNER else ()) + ("monkey", "rabbit", "cat", "squirrel")               # 재주를 부리는 동안 제자리에 있는 동물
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


def _mandarin():
    c = C(9, 9)
    c.e((1, 2, 7, 7), ORANGE)
    c.r((2, 3, 3, 3), (255, 206, 140))
    c.p([(4, 1), (7, 0), (7, 1), (5, 2)], LEAF2)
    return c.im


MAKE = {"mandarin": _mandarin, "drop": _drop, "palm": _palm, "banana": _banana, "bunch3": lambda: _bunch(3), "bunch2": lambda: _bunch(2), "carrot": _carrot,
        "carrot1": lambda: _carrot(1), "carrot2": lambda: _carrot(2), "small_carrot": _small_carrot, "leaf": _leaf, "seed": _seed,
        "fish": _fish, "honey": _honey, "blossom": _blossom, "bed": _bed, "yarn0": _yarn, "yarn1": lambda: _yarn(1), "small_yarn": _small_yarn, "acorn": _acorn, "maple": _maple, "heart": _heart}
THROW = {"capybara": ("mandarin",), "bee": ("honey", "blossom"), "hamster": ("seed",), "penguin": ("fish",), "monkey": ("banana",), "rabbit": ("small_carrot",), "cat": ("small_yarn",),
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
    "capybara": ((255, 243, 228), (150, 88, 54), (255, 214, 160), (86, 48, 28), "mandarin"),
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
    if pet == "hamster" and RUNNER:
        return spin(t)
    if pet == "hamster":
        return 0, (4 + abs(math.sin(t * 13)) * 1.5) * env, -6 * math.sin(t * 6.5) * env, ""
    if pet == "penguin" and SLIDER:
        return slip(t, room)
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
    if pet == "rabbit" and MOONER:
        return moonwalk(t, room)
    if pet == "rabbit":
        if t < 2:
            return 0, 0, (8 * math.sin(t * 16) - 8) * ramp(t, .5, .8), "dig"
        return 0, 14 * math.sin(math.pi * ramp(t, 2, 2.6)), 0, "dig"
    if pet == "cat" and CLIMBER:
        return climb(t, room)
    if pet == "cat":
        if t < 1.9:                            # 엉덩이를 씰룩이며 노린다
            return 0, 0, 3 * math.sin(t * 18) * ramp(t, .9, 1.2), "crouch" if t > .4 else ""
        jump = ramp(t, 1.9, 2.6)
        back = effects._smooth((end - .1 - t) / .8)
        return min(18, wide - 22) * effects._smooth(jump) * back, 20 * math.sin(math.pi * jump), -14 * math.cos(math.pi * jump) * (0 < jump < 1), \
            "hug" if jump == 1 and t < end - .9 else ""
    if pet == "capybara":
        return ride(t)
    if pet == "squirrel" and GLIDER:
        return glide(t, room)
    if pet == "squirrel":
        if t < EAT + .3:
            return 0, abs(math.sin(t * 9)) * 1.5 * env, 3 * math.sin(t * 4.5) * env, "juggle" if t > .2 else ""
        return 0, 6 * math.sin(math.pi * ramp(t, 4.35, 4.8)), 0, "full" if t < end - .15 else ""
    return 0, 0, 0, ""


def arc(k, a, b, over):
    """a 높이에서 뛰어 b 높이에 내려앉는 포물선의 k(0~1) 자리: (높이, 기울기 dh/dk). over: 둘 중 높은 쪽보다 더 오르는 칸"""
    peak = max(a, b) + over
    up, down = math.sqrt(peak - a), math.sqrt(peak - b)
    s = up - k * (up + down)
    return peak - s * s, 2 * s * (up + down)


def lean(k, slope, far, most):
    """나는 방향으로 몸을 기울인다. 뛰어오를 때와 내려앉을 때는 발이 바닥에 닿게 덜 기울인다"""
    tilt = -math.degrees(math.atan2(slope, far)) * .62
    return max(-most, min(most * .7, tilt)) * ramp(k, 0, .14) * (1 - .75 * ramp(k, .78, 1))


# 담장 산책: 담이 솟는다 → 웅크려 엉덩이를 씰룩인다 → 뛰어오른다 → 걷는다 → 앉아서 본다 → 걷는다 → 아래를 보고 웅크린다 → 뛰어내린다 → 담이 가라앉는다
AIM, UPJ, ON, SIT, GO, EDGE, OFF, DOWN = .5, 1.2, 1.68, 3.0, 4.3, 5.2, 5.6, 6.06
WALK_ON = ((0, 0), (UPJ, 0), (ON, 42), (ON + .22, 42), (SIT, 54), (GO, 54), (EDGE, 66), (OFF, 66), (DOWN, 110), (7.1, 110))      # (시각, 그때까지 나아간 칸)
WALL = (26, 86)                                # 담의 두 끝(처음 선 자리에서 몇 칸 앞인가)


def climbed(t):
    """담장 산책을 시작하고 t초 동안 앞으로 나아간 칸 수"""
    for (a, x), (b, y) in zip(WALK_ON, WALK_ON[1:]):
        if t < b:
            return x + (y - x) * max(0, t - a) / (b - a)
    return WALK_ON[-1][1]


def wall_high(room):
    return max(12, min(36, int(room) - 46))


def climb(t, room):
    high = wall_high(room)
    if t < AIM:
        return 0, 0, 0, "stand"
    if t < UPJ:                                # 담 위를 보며 몸을 낮추고 엉덩이를 씰룩인다
        k = ramp(t, AIM, AIM + .2)
        return 0, 0, -5 * k + 1.6 * math.sin(t * 26) * ramp(t, .75, .85) * ramp(UPJ - t, 0, .08), "leap0" if k == 1 and t < UPJ - .05 else "leap1"
    if t < ON:
        k = ramp(t, UPJ, ON)
        up, slope = arc(k, 0, high, 6)
        return 0, up, lean(k, slope, 42, 46), "leap2" if k < .3 else "leap3" if k < .72 else "leap4"
    if t < ON + .22:                           # 무릎을 굽혀 받는다
        return 0, high, 0, "leap0" if t < ON + .11 else "leap1"
    if t < EDGE:
        return 0, high, 0, "front" if SIT <= t < GO else "walk"
    if t < OFF:                                # 아래를 내려다보며 웅크린다
        return 0, high, 9 * ramp(t, EDGE, EDGE + .2), "leap1" if t < EDGE + .14 else "leap0"
    if t < DOWN:
        k = ramp(t, OFF, DOWN)
        up, slope = arc(k, high, 0, 4)
        return 0, up, lean(k, slope, 44, 40), "leap2" if k < .16 else "leap3" if k < .55 else "leap4"
    return 0, 0, 0, "leap0" if t < DOWN + .13 else "leap1" if t < DOWN + .25 else "stand"


def wall(p, t, x, foot, c, d, room):
    """벽돌담. 위에는 갓돌을 얹고 담쟁이를 늘어뜨린다."""
    high = wall_high(room)
    shown = high * effects._smooth(t / .5) * effects._smooth((7.05 - t) / .5)
    x0, gone = WALL[0], climbed(t)
    n = WALL[1] - WALL[0]
    p.save()
    p.setClipRect(QRectF(0, 0, p.device().width(), foot), Qt.ClipOperation.IntersectClip)

    def cell(u, v, w, h, color):
        """u: 담 왼쪽부터, v: 담 꼭대기부터(칸)"""
        a, b = sorted((x + d * (x0 + u - gone) * c, x + d * (x0 + u + w - gone) * c))
        top = foot - (shown - v) * c
        left, up = round(a), round(top)
        p.fillRect(QRectF(left, up, round(b) - left, round(top + h * c) - up), QColor(*color))

    cell(0, 0, n, high, (222, 198, 178))       # 줄눈
    for j, v in enumerate(range(4, high, 5)):
        for i, u in enumerate(range(-(j % 2) * 5, n, 10)):
            a, b = max(1, u + 1), min(n - 1, u + 10)
            if b > a:
                tone = ((190, 104, 80), (178, 94, 74), (202, 118, 90))[(i * 7 + j * 5) % 3]
                cell(a, v + 1, b - a, 4, tone)
                cell(a, v + 1, b - a, 1, tuple(min(255, q + 22) for q in tone))
    cell(-2, 0, n + 4, 4, (150, 152, 166))
    cell(-2, 0, n + 4, 1, (190, 192, 204))
    cell(-2, 3, n + 4, 1, (116, 118, 134))
    for u, long in ((3, 13), (6, 8), (9, 16), (50, 9), (53, 15)):
        for v in range(2, min(long, high - 1), 3):
            s = (v // 3) % 2
            cell(u + s, v, 3, 2, (86, 156, 90))
            cell(u + s, v + 1, 2, 1, (56, 118, 70))
    p.restore()


# 달나라: 구름 둘과 초승달이 뜬다 → 구름을 밟고 껑충껑충 올라간다 → 달에 앉아 흔들흔들 → 크게 뛰어 내려온다 → 밤하늘이 걷힌다
HOPS = ((.75, 1.25, 0, 0, 23, .33), (1.5, 2.0, 23, .33, 43, .67), (2.25, 2.8, 43, .67, 64, 1), (5.0, 5.95, 64, 1, 112, 0))      # (뜀, 앉음, 어디서, 높이, 어디로, 높이)
MOON_AT = 64
FLIGHT = ((0, 0), (5.95, 112))


def moon_high(room):
    return max(20, min(62, int(room) - 42))


def flew(t):
    """달나라 재주를 시작하고 t초 동안 앞으로 나아간 칸 수"""
    at = 0
    for a, b, u, _, v, _ in HOPS:
        if t >= a:
            at = u + (v - u) * ramp(t, a, b)
    return at


def dip(t, i):
    """i번째 구름이나 달이 밟혀 출렁이는 칸"""
    a = t - HOPS[i][1]
    return 0 if a < 0 else -3.2 * math.sin(min(a, 1.2) * 13) * math.exp(-a * 4.5)


def swing(t):
    """달에 앉아 있는 동안 흔들리는 각도"""
    return 8 * math.sin((t - 2.8) * 3.4) * ramp(t, 2.8, 3.2) * ramp(5.0 - t, 0, .35)


def moonwalk(t, room):
    top = moon_high(room)
    for i, (a, b, u, h, v, g) in enumerate(HOPS):
        if t < a:
            rest = h * top + (dip(t, i - 1) if i else 0)
            if i == 3 and t < a - .25:
                return 0, rest, swing(t), "front"
            return 0, max(0, rest), 0, "walk0" if i or t > a - .3 else "stand"
        if t < b:
            k = ramp(t, a, b)
            up, slope = arc(k, h * top, g * top, 5 if i < 3 else 7)
            return 0, up, lean(k, slope, v - u, 30), "walk1" if k < .25 else "walk2" if k < .72 else "walk3"
    return 0, 0, 0, "walk0" if t < 6.12 else "front" if t < 7.0 else "stand"


def sky(p, t, x, foot, c, d, room):
    """구름, 초승달, 별. 처음과 끝에는 스르르 나타났다 사라진다."""
    top, gone = moon_high(room), flew(t)
    shown = ramp(t, .1, .6) * ramp(7.0 - t, 0, .7)
    at = lambda u: x + d * (u - gone) * c
    p.save()

    def rows(cx, cy, spans, color):
        for v, a, b in spans:
            p.fillRect(QRectF(round(cx + a * c), round(cy + v * c), round(cx + b * c) - round(cx + a * c), round(cy + (v + 1) * c) - round(cy + v * c)), QColor(*color))

    for i in range(9):                         # 별
        tw = .5 + .5 * math.sin(t * 3 + i * 2.3)
        p.setOpacity(shown * (.25 + .75 * tw))
        sx, sy = at(-6 + i * 13), foot - (top * (.62 + .5 * (i * 37 % 10) / 10) + 8 * (i % 3)) * c
        rows(sx, sy, ((0, -1, 2), (-1, 0, 1), (1, 0, 1)) if i % 3 == 0 else ((0, 0, 1),), (255, 226, 130))
    for i in range(2):                         # 구름
        u, h = HOPS[i][4], HOPS[i][5]
        p.setOpacity(shown)
        cy = foot - (h * top + dip(t, i) - 1) * c
        for dy, color in ((1, (186, 204, 232)), (0, (250, 252, 255))):
            for bx, by, r in ((-11, 4, 5), (-5, 5, 6), (3, 4, 6), (10, 3, 5), (15, 5, 3), (-15, 6, 3)):
                rows(at(u), cy + dy * c, [(by + v, bx - round(math.sqrt(r * r - v * v)), bx + round(math.sqrt(r * r - v * v))) for v in range(-r, min(r, 8 - by) + 1)], color)
    p.setOpacity(shown)                        # 초승달: 그릇처럼 누워 토끼를 담는다
    p.translate(at(MOON_AT), foot - (top + dip(t, 2) + 8) * c)
    p.rotate(swing(t) * d)
    for part, color in ((0, (246, 196, 84)), (1, (255, 226, 138))):
        for v in range(-19, 20):
            big, v2 = 19 - part, v + 9
            if abs(v) > big:
                continue
            a = math.sqrt(big * big - v * v)
            hole = math.sqrt(max(0, 16.5 ** 2 - v2 * v2)) if abs(v2) < 16.5 else 0
            if hole >= a or v < -6:
                continue
            if hole:
                rows(0, 0, ((v, -round(a), -round(hole)), (v, round(hole), round(a))), color)
            else:
                rows(0, 0, ((v, -round(a), round(a)),), color)
    rows(0, 0, ((11, -7, -4), (12, -7, -4), (13, 3, 5), (10, 6, 8)), (238, 190, 92))
    p.restore()


# 쳇바퀴: 바퀴가 나온다 → 달린다(점점 빨리) → 바퀴에 실려 두 바퀴 빙글 → 어질어질 → 웃는다
DASH, WHIRL, DIZZY, CALM = .6, 3.6, 5.0, 6.1
RIM = 29                                       # 바퀴 반지름(칸)


def turned(t):
    """바퀴가 돈 각도(라디안). 달리는 동안 빨라지고, 실려 도는 동안 햄스터와 함께 두 바퀴 돌고 선다."""
    k = max(0, min(t, WHIRL) - DASH)
    a = 1.2 * k + 1.0 * k * k
    if t > WHIRL:
        a += whirled(t)
    return a


def whirled(t):
    """햄스터가 바퀴에 실려 돈 각도(라디안)"""
    k = ramp(t, WHIRL, DIZZY)
    return 4 * math.pi * (1 - (1 - k) ** 1.5)


def spin(t):
    on = 4 * effects._smooth(t / .5) * effects._smooth((6.95 - t) / .5)       # 바퀴 안쪽 바닥의 높이
    if t < DASH:
        return 0, on, 0, "stand"
    if t < WHIRL:
        return 0, on + abs(math.sin(t * 15)) * .8, -4 * ramp(t, 2, WHIRL), "walk"
    if t < DIZZY:                              # 발을 바깥으로 두고 바퀴를 따라 돈다
        a, arm = whirled(t), RIM - 3 - 18
        return -arm * math.sin(a), on + arm * (1 - math.cos(a)), math.degrees(a) % 360, "stand"
    return 0, on, 9 * math.sin((t - DIZZY) * 7) * ramp(6.6 - t, 0, .8), "front"


def wheel(p, t, x, foot, c, d, back):
    k = effects._smooth(t / .5) * effects._smooth((6.95 - t) / .5)
    r = RIM * k
    if r < 3:
        return
    cy, turn = foot - (r + 1) * c, -turned(t) * -d
    if back:
        for i in range(8):                     # 뒤판의 살
            a = turn + i * math.pi / 4
            for j in range(3, int(r) - 2):
                effects._cell(p, x + math.cos(a) * j * c, cy + math.sin(a) * j * c, c, (176, 190, 214))
        for i in range(int(r * 6.6)):          # 바퀴: 바깥 테두리, 색 띠, 안쪽 그늘
            a = i / (r * 6.6) * 2 * math.pi
            mark = int((a - turn) / (2 * math.pi) * 16) % 2
            for j, col in ((r - 2, (206, 120, 72)), (r - 1, (255, 176, 92) if mark else (255, 228, 176)), (r, (178, 92, 60))):
                effects._cell(p, x + math.cos(a) * j * c, cy + math.sin(a) * j * c, c * 1.15, col)
        return
    for side in (-1, 1):                       # 앞쪽 받침대: 바닥 양옆에서 바퀴를 받친다
        for v in range(round(11 * k)):
            effects._cell(p, x + side * (r * .62 + 7 - v * .55) * c, foot - (v + .5) * c, c * 1.1, (122, 142, 180) if v % 4 else (152, 172, 208), 2)
    p.fillRect(QRectF(x - (r * .62 + 11) * c, foot - 2 * c * k, (r * 1.24 + 22) * c, 2 * c * k), QColor(104, 122, 160))
    if DIZZY < t < CALM:                       # 머리 위를 도는 별
        for i in range(3):
            a = t * 6 + i * 2.1
            sx, sy = x + math.cos(a) * 11 * c, foot - (43 + math.sin(a) * 2.5) * c
            col = (255, 205, 72) if math.sin(a) < 0 else (226, 168, 48)
            for ox, oy in ((-1, 0), (0, 0), (1, 0), (0, -1), (0, 1)):
                effects._cell(p, sx + ox * c, sy + oy * c, c, col, 1)


# 눈 언덕 미끄럼: 언덕이 솟는다 → 뒤뚱뒤뚱 올라간다 → 꼭대기에서 휘청 → 뒤로 넘어져 등으로 미끄러져 내려온다 → 별이 돈다 → 벌떡 일어나 멋쩍게 웃는다
WOBBLE, FALL, FLAT, STOP, RISE, UP = 2.9, 3.7, 4.05, 6.0, 6.8, 7.2
SKID = ((0, 0), (.7, 0), (WOBBLE, 50), (FALL, 57), (FLAT, 63), (STOP, 150), (8.2, 150))
HILL = (6, 48, 60, 108)                        # 오르막 시작, 꼭대기 시작과 끝, 내리막 끝(처음 선 자리에서 몇 칸 앞인가)
ICE = (-22, 172)


def skidded(t):
    """재주를 시작하고 t초 동안 앞으로 나아간 칸 수"""
    for (a, x), (b, y) in zip(SKID, SKID[1:]):
        if t < b:
            k = max(0, t - a) / (b - a)
            return x + (y - x) * (effects._smooth(k) * .6 + (1 - (1 - k) ** 2) * .4 if a == FLAT else k)
    return SKID[-1][1]


def hill(u, room):
    """처음 선 자리에서 u칸 앞의 눈 높이(칸)"""
    a, b, c, d = HILL
    return max(10, min(34, int(room) - 52)) * effects._smooth((u - a) / (b - a)) * effects._smooth((d - u) / (d - c))


def snow(t):
    """눈밭이 솟은 정도 0~1"""
    return effects._smooth(t / .65) * effects._smooth((8.15 - t) / .6)


def slip(t, room):
    """펭귄이 언덕을 넘는 (옆으로, 위로, 기울기, 자세)"""
    u, k0 = skidded(t), snow(t)
    on = (2 + hill(u, room)) * k0
    slope = math.degrees(math.atan((hill(u + 3, room) - hill(u - 3, room)) / 6)) * k0
    if t < WOBBLE:
        return 0, on, 4 * math.sin(t * 13) * ramp(t, .7, .9) - slope * .35, "walk" if t > .7 else "stand"
    if t < FALL:                               # 점점 크게 휘청거린다
        k = ramp(t, WOBBLE, FALL)
        return 0, on + abs(math.sin(k * 12)) * 1.5, (6 + 18 * k) * math.sin(k * 4 * math.pi), "walk"
    if t < FLAT:
        k = ramp(t, FALL, FLAT)
        return 0, on + 8 * math.sin(k * math.pi) - 4 * k, -84 * effects._smooth(k) - slope * k, "stand"
    if t < STOP:                               # 등으로 미끄러지며 발을 바둥거린다
        k = ramp(t, FLAT, STOP)
        return 0, on - 4, -84 - slope + 6 * math.sin(t * 15) * (1 - k), "walk"
    if t < RISE:
        return 0, on - 4, -84 + 2 * math.sin(t * 5), "stand"
    if t < UP:
        k = ramp(t, RISE, UP)
        return 0, on - 4 * (1 - k) + 9 * math.sin(k * math.pi), -84 * (1 - effects._smooth(k)), "stand"
    return 0, on, 9 * math.sin((t - UP) * 17) * ramp(UP + .7 - t, 0, .4), "front"


def ice(p, t, x, foot, c, d, back, room):
    gone, k0 = skidded(t), snow(t)
    base, foot = foot, foot - (2 + hill(gone, room)) * k0 * c + 2 * c          # 바닥 선과 펭귄이 닿은 눈 위
    if back:
        def cell(u, up, w, h, color):
            l, r = sorted((round(x + d * (u - gone) * c), round(x + d * (u + w - gone) * c)))
            top, low = round(base - up * c), min(round(base - (up - h) * c), round(base))
            if low > top and r > 0 and l < p.device().width():
                p.fillRect(QRectF(l, top, r - l, low - top), QColor(*color))

        for at, tall in ((22, 15), (33, 11), (92, 13)):        # 언덕 뒤의 작은 전나무
            foot_at = (hill(at, room) + 1) * k0
            for v in range(round(tall * k0)):
                half = 1 + (v % 5) + v // 4
                cell(at - half, foot_at + tall * k0 - v, half * 2 + 1, 1, (56, 112, 96) if v % 5 in (0, 4) else (78, 142, 118))
        for u in range(ICE[0], ICE[1]):
            high = round((2 + hill(u, room)) * k0)
            if high < 1:
                continue
            cell(u, high, 1, high, (214, 232, 248))
            cell(u, high, 1, 2, (250, 253, 255))
            if high > 7:                       # 아래로 갈수록 푸른 그늘
                cell(u, high - 5 - u % 2, 1, high, (194, 218, 240))
            if high > 16:
                cell(u, high - 13 - u % 2, 1, high, (174, 204, 232))
            if u > HILL[3] - 6 and high <= 4:  # 언덕 아래는 매끈한 얼음
                cell(u, high, 1, 1, (232, 248, 255))
                cell(u, high - 1, 1, 1, (160, 214, 242))
        return
    if FLAT < t < STOP:                        # 미끄러지며 튀는 얼음 가루
        for i in range(10):
            s = (t * 2.6 + i * .37) % 1
            size = c * (1.6 if i % 3 else 1) * (1 - ramp(t, FLAT, STOP) * .7)
            effects._cell(p, x - d * (10 + 26 * s + i % 4) * c, foot - (3 + 12 * s * (1 - s) * (1 + i % 3)) * c, size, (236, 250, 255) if i % 2 else (160, 214, 242))
    if STOP - .2 < t < RISE:                   # 머리 위를 도는 별
        for i in range(3):
            a = t * 6 + i * 2.1
            sx, sy, near = x - d * 17 * c + math.cos(a) * 9 * c, foot - (25 + math.sin(a) * 2.5) * c, math.sin(a) < 0
            col = (255, 205, 72) if near else (226, 168, 48)
            effects._cell(p, sx - c, sy, c, col, 1)
            effects._cell(p, sx, sy, c, col, 1)
            effects._cell(p, sx + c, sy, c, col, 1)
            effects._cell(p, sx, sy - c, c, col, 1)
            effects._cell(p, sx, sy + c, c, col, 1)


# 하늘다람쥐: 나무가 솟는다 → 기둥에 매달려 → 타고 올라간다 → 두리번 → 뛰어내리며 날개막을 편다 → 내려앉는다
CLING, TOP, LEAP, SPREAD, TOUCH = .95, 2.5, 3.0, 3.35, 6.3
FLY = ((0, 0), (.6, 0), (CLING, 13), (LEAP, 13), (TOUCH, 150), (6.8, 150))
TRUNK = 36                                     # 기둥이 처음 선 자리에서 몇 칸 앞인가


def tree_high(room):
    """다람쥐가 올라가는 높이(칸)"""
    return max(14, min(92, int(room) - 42))


def flown(t):
    """재주를 시작하고 t초 동안 앞으로 나아간 칸 수"""
    for (a, x), (b, y) in zip(FLY, FLY[1:]):
        if t < b:
            k = max(0, t - a) / (b - a)
            return x + (y - x) * (1 - (1 - k) ** 1.25 if a == LEAP else k)
    return FLY[-1][1]


def glide(t, room):
    high = tree_high(room)
    if t < .6:
        return 0, 0, 3 * math.sin(t * 22) * ramp(t, .2, .4), "stand"
    if t < CLING:                              # 기둥으로 폴짝 뛰어 매달린다
        k = ramp(t, .6, CLING)
        return 0, 5 * k + 5 * math.sin(k * math.pi), -78 * k, "stand"
    if t < TOP:                                # 네 번에 나눠 쑥쑥 올라간다
        n, u = divmod(ramp(t, CLING, TOP) * 4, 1)
        return 0, 5 + (high - 5) * min(1, (n + effects._smooth(u * 1.35)) / 4), -78 + 5 * math.sin(t * 24), "walk"
    if t < LEAP:
        return 0, high, -78 + 8 * math.sin((t - TOP) * 9), "stand"
    if t < SPREAD:
        k = ramp(t, LEAP, SPREAD)
        return 0, high + 3 * math.sin(k * math.pi), -78 * (1 - k) + 16 * k, "stand" if k < .55 else "glide"
    if t < TOUCH:                              # 물결치듯 미끄러져 내려온다
        k = ramp(t, SPREAD, TOUCH)
        wave = math.sin(k * math.pi) * math.sin(k * 4 * math.pi)
        return 0, max(0, high * (1 - k ** 1.3) + 5 * wave), (14 + 7 * math.cos(k * 4 * math.pi)) * ramp(TOUCH - t, 0, .35), "glide"
    return 0, 4 * math.sin(math.pi * ramp(t, TOUCH, TOUCH + .3)), 0, "stand"


LEAVES = ((0, -8, 15, 9), (-13, -2, 11, 8), (13, -1, 11, 8), (-7, 6, 11, 7), (8, 7, 11, 7), (0, 1, 13, 9))      # 잎 덩어리 (가로, 세로, 반지름 둘)


def tree(p, t, x, foot, c, d, room):
    """다람쥐가 타는 나무. 도트로 명암을 넣고, 다람쥐가 내려앉으면 가라앉는다."""
    high = tree_high(room) + 22
    shown = (high + 18) * effects._smooth(t / .6) * effects._smooth((6.75 - t) / .7)
    if shown < 1:
        return
    p.save()
    p.setClipRect(QRectF(0, 0, p.device().width(), foot), Qt.ClipOperation.IntersectClip)
    mid, top = x + d * (TRUNK - flown(t)) * c, foot - (shown - 18) * c

    def cell(u, v, w, h, color):
        a, b = round(mid + u * c), round(top + v * c)
        p.fillRect(QRectF(a, b, round(mid + (u + w) * c) - a, round(top + (v + h) * c) - b), QColor(*color))

    for v in range(0, high, 2):                # 기둥: 밑동으로 갈수록 넓다
        half = 4 + max(0, v - high + 12) // 4
        cell(-half, v, half * 2, 2, (142, 98, 66))
        cell(-half, v, 2, 2, (170, 122, 84))
        cell(half - 2, v, 2, 2, (110, 74, 52))
        if v % 8 == 2:
            cell(-1 + (v // 8 % 3) - 1, v, 1, 4, (110, 74, 52))
    for color, dy, k in (((52, 112, 70), 2, 1), ((84, 154, 88), 0, .92), ((122, 188, 104), -3, .55)):
        for lx, ly, rx, ry in LEAVES:
            for v in range(-ry, ry + 1):
                wide = round(rx * k * math.sqrt(max(0, 1 - (v / (ry * k)) ** 2))) if abs(v) <= ry * k else 0
                if wide:
                    cell(lx - wide, ly + v + dy, wide * 2, 1, color)
    p.restore()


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


# 거북이 타기: 발밑에서 거북이가 솟아 태운다 → 느릿느릿 걷는 동안 콧물 방울이 숨 쉬듯 커졌다 작아진다 → 멈추면 방울이 크게 부풀다 톡 터진다 → 화들짝 → 내려 주고 거북이는 들어간다
RISEN, SET_OFF, HALT, POP, SINK, LANDED = 1.3, 1.6, 7.6, 8.3, 8.8, 9.6
AMBLE = ((0, 0), (SET_OFF, 0), (HALT, 60), (10.4, 60))
SEAT, DEEP = 15, 19                            # 등에 앉은 높이, 거북이가 다 숨는 깊이(칸)
BREATH = 2                                     # 한 숨(초)
NOSE = (16.3, 16.7)                            # 앉은 자리에서 콧구멍까지 (앞으로, 위로)


def ambled(t):
    """재주를 시작하고 t초 동안 거북이가 나아간 칸 수"""
    return 60 * ramp(t, SET_OFF, HALT)


def risen(t):
    """거북이가 바닥 위로 올라온 정도 0~1"""
    return effects._smooth(ramp(t, .35, RISEN)) * effects._smooth(ramp(-t, -LANDED, -SINK))


def ride(t):
    up = max(0, SEAT - DEEP * (1 - risen(t)))
    if t < .5:
        return 0, up, 3 * math.sin(t * 24) * ramp(t, .2, .3) * ramp(-t, -.5, -.4), "stand"
    if t < LANDED:
        step = ambled(t) * math.pi / 5.33      # 거북이 걸음에 맞춰 흔들린다
        start = 4 * math.sin(math.pi * ramp(t, POP, POP + .3))
        return 0, up - .5 * abs(math.sin(step)) + start, 1.6 * math.sin(step), "ride"
    return 0, 3 * math.sin(math.pi * ramp(t, LANDED, LANDED + .3)), 0, "front"


def puffed(t):
    """콧물 방울의 반지름(칸). 없으면 0"""
    if not SET_OFF <= t < POP:
        return 0
    if t < HALT:
        return .7 + 2.2 * math.sin(math.pi * (t - SET_OFF) / BREATH) ** 2
    return .7 + 3.6 * effects._smooth(ramp(t, HALT, POP - .1))


@lru_cache(64)
def _turtle(step, big, flip):
    im = pets.traced.turtle(step, big)
    q = QImage(im.tobytes(), im.width, im.height, im.width * 4, QImage.Format.Format_RGBA8888).copy()
    return q.flipped(Qt.Orientation.Horizontal) if flip else q


def shell(p, t, x, foot, c, d):
    k = risen(t)
    if k <= 0:
        return
    big = max(2, math.ceil(c * p.device().devicePixelRatioF()))
    p.save()
    p.setClipRect(QRectF(0, 0, 9999, foot))
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    p.drawImage(QRectF(x - 20 * c, foot - DEEP * k * c, 40 * c, DEEP * c), _turtle(int(ambled(t) * 1.5) % 8, big, d < 0))
    p.restore()
    if t < RISEN or SINK < t:                  # 드나들 때 이는 먼지
        for i in range(8):
            s = (t * 1.9 + i * .31) % 1
            effects._cell(p, x + (1 if i % 2 else -1) * (15 + 9 * s) * c, foot - (1 + 5 * s * (1 - s) * (1 + i % 3)) * c, c * (1.5 - s), DUST if i % 3 else SAND)


def snot(p, t, x, foot, c, d):
    up = ride(t)[1]
    nx, ny, r = x + NOSE[0] * d * c, foot - (up + NOSE[1]) * c, puffed(t)
    if r:
        u, n = c / 3, round(r * 3)             # 그림과 같은 잔 도트로 그린다
        cx, high = nx + (n + 1) * d * u, max(1, n // 4)
        for j in range(-n, n + 1):
            half = round(math.sqrt((n + .4) ** 2 - j * j))
            for i in range(-half, half + 1):
                rim = (abs(i) + 1) ** 2 + j * j > (n + .4) ** 2 or i * i + (abs(j) + 1) ** 2 > (n + .4) ** 2
                lit = n // 4 <= i < n // 4 + high and -n // 2 - high < j <= -n // 2
                col = (92, 146, 208) if rim else (255, 255, 255) if lit else (122, 186, 244) if j > n * .45 else (184, 224, 252)
                l, top = round(cx + (i * d - .5) * u), round(ny + (j - .5) * u)
                p.fillRect(QRectF(l, top, round(cx + (i * d + .5) * u) - l, round(ny + (j + .5) * u) - top), QColor(*col))
    elif 0 <= t - POP < .4:                    # 톡
        k = (t - POP) / .4
        for i in range(9):
            a = i * 2 * math.pi / 9
            far = 3.5 + 6 * k
            effects._cell(p, nx + (4 * d + far * math.cos(a)) * c, ny + (far * math.sin(a) + 5 * k * k) * c, c * (1.3 - .7 * k), (122, 186, 244) if i % 2 else (210, 236, 255))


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
    elif pet == "hamster" and RUNNER:
        wheel(p, t, x, foot, c, d, back)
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
    elif pet == "penguin" and SLIDER:
        ice(p, t, x, foot, c, d, back, room)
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
    elif pet == "rabbit" and MOONER:
        if back:
            sky(p, t, x, foot, c, d, room)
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

    elif pet == "cat" and CLIMBER:
        if back:
            wall(p, t, x, foot, c, d, room)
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

    elif pet == "capybara":
        shell(p, t, x, foot, c, d) if back else snot(p, t, x, foot, c, d)
    elif pet == "squirrel" and GLIDER:
        if back:
            tree(p, t, x, foot, c, d, room)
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
