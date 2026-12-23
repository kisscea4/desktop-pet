"""물 뿜기와 파도 점프. 시간만 받아 그리는 도트 효과라 상태를 갖지 않는다. 단위 c는 도트 한 칸의 크기(px)."""
import math
import random

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor

FOUNTAIN_SEC, JUMP_SEC = 3.6, 4.3
GRAVITY = 62                       # 칸/초²
_rnd = random.Random(7)
# (나오는 시각, 옆 속도, 위 속도, 밝은 물방울인가)
DROPS = [(i * .018, _rnd.uniform(-13, 13), _rnd.uniform(44, 62), i % 3 == 0) for i in range(125)]
SPLASH = [(0, _rnd.uniform(-26, 26), _rnd.uniform(16, 42), i % 2 == 0) for i in range(34)]


def _cell(p, x, y, c, color, h=1):
    p.fillRect(QRectF(round(x), round(y), max(1, round(c)), max(1, round(c * h))), QColor(*color[:3]))


def _drops(p, drops, t, x, y, c, water, light, floor):
    for start, vx, vy, bright in drops:
        a = t - start
        if a < 0:
            continue
        py = y - (vy * a - GRAVITY * a * a / 2) * c
        if py < floor:
            _cell(p, x + vx * a * c, py, c * (1.4 if bright else 1), light if bright else water)


def fountain(p, t, x, y, c, water, light, floor):
    """숨구멍 (x, y)에서 물기둥이 솟고 방울이 흩어진다."""
    p.setPen(Qt.PenStyle.NoPen)
    if t < 2.4:
        top = min(1, t * 4) * (24 + 2 * math.sin(t * 22))
        for i in range(int(top)):
            wide = 2 if i < top * .6 else 1
            for k in range(-wide, wide + 1):
                _cell(p, x + k * c, y - i * c, c, light if k == 0 or (i + int(t * 20)) % 5 == 0 else water)
    _drops(p, DROPS, t, x, y, c, water, light, floor)


def _smooth(k):
    k = max(0, min(1, k))
    return k * k * (3 - 2 * k)


DEPTH = 1.15                       # 완전히 잠기는 깊이(고래 키의 배수)


def jump_pose(t, h, peak):
    """점프 중의 (아래로 내려간 거리 px, 기울기 도). 음수 거리는 물 위로 솟은 것, 양수 기울기는 머리가 아래.
    파도를 탐 → 잠수 → 솟구쳐 점프 → 풍덩 → 다시 떠오름"""
    deep = h * DEPTH
    if t < 1:
        return -2.5 * math.sin(t * 9) * min(1, t * 3), 5 * math.sin(t * 9)
    if t < 1.5:
        k = _smooth((t - 1) / .5)
        return deep * k, 34 * k
    if t < 1.75:
        return deep, -40
    if t < 3.05:
        k = (t - 1.75) / 1.3
        return deep - (deep + peak) * 4 * k * (1 - k), -42 + 84 * k
    if t < 3.35:
        return deep, 0
    return deep * (1 - _smooth((t - 3.35) / .5)), 0


# 오른쪽으로 말리는 물마루. L 거품, W 물
CREST = ("......LLLLL.....", "....LLWWWWWLL...", "...LWWWWWWWWWL..", "..LWWWWLLLLWWL..", "..LWWWL....LWL..",
         ".LWWWL......LL..", ".LWWWL....L.L...", ".LWWWWL.........", "LWWWWWWL........", "WWWWWWWWLL......",
         "WWWWWWWWWWLLLLLL")
STEP, TALL = 16, len(CREST)


def waves(p, t, x, foot, half, c, water, light, deep, direction, back):
    """물마루가 줄지어 direction 쪽으로 밀려간다. back이면 고래 뒤에 깔리는 짙은 물결(말린 모양이 또렷해 보이는 바탕)."""
    p.setPen(Qt.PenStyle.NoPen)
    env = _smooth(t / .7) * _smooth((JUMP_SEC - t) / .8)

    def column(u, top, bottom, color):
        """칸 단위 세로 막대. 이웃 칸과 틈이나 겹침이 없게 경계를 맞춘다."""
        if direction < 0:
            u = -u - 1
        x0, y0 = round(x + u * c), round(foot - top * c)
        p.fillRect(QRectF(x0, y0, round(x + (u + 1) * c) - x0, round(foot - bottom * c) - y0), QColor(*color[:3]))

    def height(u):
        return env * max(0, 1 - (u / half) ** 2) ** .6

    if back:
        shade = tuple(round(v * .78) for v in deep[:3])
        for u in range(-half, half):
            top = round((7.5 + 1.2 * math.sin(u * .4 - t * 7)) * height(u))
            if top > 0:
                column(u, top, 0, shade)
        return
    scroll = int(t * 24)
    color = {"L": light, "W": water}
    for n in range(-half // STEP - 2, half // STEP + 2):
        base = n * STEP + scroll % STEP
        sink = round(TALL * (1 - height(max(-half, min(half, base + 7)))))      # 물마루는 통째로 오르내린다
        for i in range(STEP):
            if not -half <= base + i < half:
                continue
            for j, row in enumerate(CREST):
                top = TALL - j - sink
                if row[i] != "." and top > 0:
                    column(base + i, top, top - 1, color[row[i]])


def landing(p, t, x, foot, c, water, light):
    """떨어져 닿을 때 한 번 튀는 물."""
    p.setPen(Qt.PenStyle.NoPen)
    _drops(p, SPLASH, t, x, foot - c, c, water, light, foot)


def splashes(p, t, x, foot, c, water, light):
    """물 밖으로 나올 때와 다시 들어갈 때 튀는 물."""
    p.setPen(Qt.PenStyle.NoPen)
    for at in (1.85, 2.95):
        if t > at:
            _drops(p, SPLASH, t - at, x, foot - 3 * c, c, water, light, foot)
