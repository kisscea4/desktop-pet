"""멀리서 이쪽으로 뛰어오기. 네발 동물의 앞모습은 여기서 그리고, 고래·펭귄·벌은 look.py의 정면 그림을 쓴다. 머리는 pets.py의 앉은 그림에서 가져와 모자와 왕관도 따라온다."""
import math

from PIL import Image, ImageChops, ImageDraw

from canvas import BR, BR2, C, FACE, GOLD, K, PINK, RED, WHT
from walk import CAPE

FRAMES, GW, GH = 8, 54, 58                 # 한 걸음의 장면 수, 그림 크기(칸)
G = GH - 2                                 # 발이 닿는 줄
COME_SEC, AWAY, ARRIVE = 4.4, .45, 3.3     # 전체 시간, 멀어지는 데 걸리는 시간, 다 뛰어온 시각
FAR, NEAR = .22, 1.6                       # 가장 멀 때와 코앞일 때의 크기
PAD = (240, 130, 144)
# 머리 타원, 귀와 모자가 있는 칸, 몸·그늘·배·발 색
RUNNERS = {
    "cat": ((7, 8, 33, 26), (3, 0, 36, 14), (238, 156, 78), (200, 112, 48), WHT, WHT),
    "squirrel": ((10, 7, 34, 25), (11, 0, 34, 12), (192, 116, 64), (112, 62, 38), (255, 238, 212), (226, 158, 100)),
    "monkey": ((9, 3, 31, 22), (4, 0, 36, 17), BR, BR2, FACE, FACE),
    "hamster": ((6, 8, 34, 25), (2, 0, 34, 14), (240, 172, 98), (206, 126, 62), (255, 246, 228), PINK),
    "rabbit": ((8, 10, 32, 26), (11, 0, 29, 14), (250, 246, 240), (224, 214, 212), WHT, (250, 246, 240)),
}


def head(sitting, box, top):
    """앉은 그림(40x36)에서 머리만 오려 외곽선을 두른다."""
    m = Image.new("L", sitting.size)
    d = ImageDraw.Draw(m)
    d.ellipse(box, fill=255)
    d.rectangle(top, fill=255)
    m = ImageChops.multiply(m, sitting.getchannel("A").point(lambda v: 255 if v else 0))
    out = Image.new("RGBA", sitting.size)
    for at in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        out.paste(K + (255,), at, m)
    out.paste(sitting, (0, 0), m)
    return out


def draw(pet, sitting, st, t, paint):
    """t번째 장면. 앞발을 번갈아 내밀고 대각선 뒷발이 함께 나간다. paint는 원래 색을 고른 색으로 바꾸는 함수."""
    box, ears, *cols = RUNNERS[pet]
    B, S, belly, paw = map(paint, cols)
    if pet == "cat" and st == 2:
        paw = (150, 84, 50)                    # 장화
    dim = tuple(round(v * .86) for v in paw)
    c, w = C(GW, GH), 2 * math.pi
    sn = math.sin(w * t / FRAMES)
    lift, lean, sw = round(4 * abs(sn) ** .8), round(1.4 * sn), round(2 * math.cos(w * t / FRAMES))
    cx, top = 27 + lean, G - 20 - lift
    if pet == "cat":
        c.l([(cx + 4, top + 6), (cx + 13, top + 3), (cx + 18, top - 3), (cx + 18 + sw, top - 11)], B, 3, True)
    elif pet == "squirrel":
        c.e((cx + 3, top - 18 + sw, cx + 19, top + 9), B)
        c.l([(cx + 14, top - 12 + sw), (cx + 15, top + 1)], S, 3)
    elif pet == "monkey":
        c.l([(cx + 4, top + 7), (cx + 15, top + 5), (cx + 19, top - 1), (cx + 18 + sw, top - 7), (cx + 15 + sw, top - 7)], B, 2, True)
    if st == 3:                                # 망토가 뒤로 날린다
        c.p([(cx - 8, top + 2), (cx + 8, top + 2), (cx + 16 + sw, top + 13), (cx - 16 + sw, top + 13)], CAPE[pet])
    for s in (-1, 1):                          # 뒷다리는 몸 바깥쪽 뒤에 작게 보인다
        x, fy = cx + s * 9, G - 2 - round(6 * max(0, -s * sn))
        c.p([(x - 2, top + 8), (x + 2, top + 8), (x + 2, fy - 2), (x - 2, fy - 2)], S)
        c.e((x - 3, fy - 3, x + 3, fy), dim)
    b = c.e((cx - 10, top, cx + 10, top + 14), B)
    c.e((cx - 5, top + 6, cx + 5, top + 20), belly, False, b)
    for s in sorted((-1, 1), key=lambda s: s * sn):    # 내민 앞발을 나중에 그려 앞에 둔다
        r = s * sn
        if r > 0:                              # 이쪽으로 뻗은 발은 크고 발바닥이 보인다
            x, fy, q = cx + s * round(6 + r), G - round(9 * r), 3 + round(2.4 * r)
        else:
            x, fy, q = cx + s * round(5 + r), G, 3
        c.p([(cx + s * 5 - 2, top + 8), (cx + s * 5 + 2, top + 8), (x + 2, fy - 3), (x - 2, fy - 3)], B)
        c.e((x - q, fy - 2 * q + 1, x + q, fy), paw)
        if r > .3:
            pad, m = PAD if paw != PINK else (220, 96, 116), fy - q
            c.e((x - 2, m, x + 2, fy - 2), pad, False)
            for d in (-3, 0, 3):
                c.r((x + d - (d > 0), m - 3 + (d != 0), x + d + (d <= 0), m - 2 + (d != 0)), pad)
    if st == 1 and pet == "cat":
        c.r((cx - 6, top + 8, cx + 6, top + 9), RED, True)
        c.e((cx - 2, top + 9, cx + 2, top + 13), GOLD)
    h = head(sitting, box, ears)
    x, y = 27 + round(lean * 1.5) - (box[0] + box[2]) // 2, top + 9 - box[3] + (abs(sn) > .9)
    c.im.alpha_composite(h, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))
    return c.im


def tilt(pet, t):
    """뛰어오는 동안 좌우로 기우뚱하는 각도"""
    if pet in RUNNERS or not AWAY <= t < ARRIVE:
        return 0
    edge = min(1, (t - AWAY) / .3, (ARRIVE - t) / .3)
    return edge * (10 * math.sin(2 * math.pi * (t - AWAY) * 18 / FRAMES) if pet == "penguin" else 7 * math.sin((t - AWAY) * 5))


def zoom(t):
    """뛰어오기 시작한 지 t초일 때의 크기. 통 튀며 멀어졌다가 뛰어와서, 코앞에 앉았다가 제 크기로 돌아온다."""
    if t < AWAY:
        k = t / AWAY
        return 1 + (FAR - 1) * k * k * (3 - 2 * k)
    if t < ARRIVE:                             # 가까울수록 빨리 커진다
        k = (t - AWAY) / (ARRIVE - AWAY)
        return 1 / (1 / FAR + (1 / NEAR - 1 / FAR) * k ** .8)
    k = min(1, max(0, (t - ARRIVE - .7) / (COME_SEC - ARRIVE - .7)))
    return NEAR + (1 - NEAR) * k * k * (3 - 2 * k)
