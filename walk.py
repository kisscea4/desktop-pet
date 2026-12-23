"""걸어갈 때의 옆모습. 오른쪽으로 걷는다. t(0~FRAMES-1)는 걸음의 장면 번호다. 색은 pets.py의 원래 색과 같아야 색 바꾸기가 된다."""
import math

from canvas import BR, BR2, C, FACE, GOLD, K, PINK, RED, WHT, big_eye, crown

FRAMES = 10                                # 한 걸음의 장면 수. 한 칸 나아갈 때마다 한 장면이라 발이 미끄러지지 않는다
REACH, STANCE = 3, .6                      # 발이 앞뒤로 닿는 칸 수, 한 걸음 중 땅을 딛고 있는 비율
HOP = 20                                   # 토끼가 한 번 뛰는 칸 수
PACE = {"rabbit": .8}                      # 고래·벌에 견준 걷는 빠르기. 없으면 SLOW
SLOW = .55
CAPE = {"hamster": RED, "monkey": RED, "rabbit": (70, 84, 170), "cat": (150, 60, 120), "squirrel": (40, 120, 96), "penguin": (120, 72, 180)}


def foot_at(t, lag):
    """발의 (앞뒤, 높이). 딛는 동안 몸 아래로 밀려나고, 나머지 동안 들어서 앞으로 옮긴다."""
    u = (t / FRAMES - lag) % 1
    if u < STANCE:
        return round(REACH - 2 * REACH * u / STANCE), 0
    k = (u - STANCE) / (1 - STANCE)
    return round(-REACH + 2 * REACH * (.5 - .5 * math.cos(math.pi * k))), round(2 * math.sin(math.pi * k))


def leg(c, x, t, lag, col, sock, top, w=3):
    """무릎이 살짝 굽는 다리"""
    dx, up = foot_at(t, lag)
    knee = round(dx * .4) + (1 if up else 0)
    c.p([(x, top), (x + w, top), (x + w + knee, 27 - up // 2), (x + w + dx, 31 - up), (x + dx, 31 - up), (x + knee, 27 - up // 2)], col)
    c.r((x + dx, 31 - up, x + w + 1 + dx, 33 - up), sock, True)
    c.r((x + dx, 29 - up, x + w + dx, 30 - up), col)               # 발목의 선을 지워 다리와 발을 잇는다


def trunk(c, t, box, col, far, sock, back, front):
    """몸통과 네 다리. 뒷발 → 같은 쪽 앞발 → 반대쪽 뒷발 → 반대쪽 앞발 순서로 딛는다. 먼 쪽 발은 조금 어둡다."""
    dim, (x0, y0, x1, y1) = tuple(round(v * .84) for v in sock), box
    leg(c, back + 4, t, .5, far, dim, y1 - 6)
    leg(c, front + 3, t, .75, far, dim, y1 - 6)
    b = c.e(box, col)
    leg(c, back, t, 0, col, sock, y1 - 5)
    leg(c, front, t, .25, col, sock, y1 - 5)
    c.e((x0 + 1, y0 + 1, x1 - 1, y1 - 1), col, False)              # 허벅지를 몸과 잇는다
    return b


def bob(t):
    """한 걸음에 두 번 오르내리는 몸"""
    return round(.5 + .5 * math.sin(4 * math.pi * t / FRAMES))


def sway(t):
    return round(1.6 * math.sin(2 * math.pi * t / FRAMES))


def cape(c, pet, y=17):
    c.p([(24, y), (13, y + 1), (4, y + 8), (6, y + 12), (22, y + 9)], CAPE[pet])
    c.l([(5, y + 10), (20, y + 8)], GOLD)


def collar(c, y=22):
    c.l([(20, y - 1), (26, y + 2)], RED, 2, True)
    c.e((23, y + 1, 27, y + 5), GOLD)


def hamster(st, t, eye):
    c = C()
    B, L, S, cream = (240, 172, 98), (250, 196, 130), (206, 126, 62), (255, 246, 228)
    up = bob(t)
    c.e((4, 21 - up, 8, 25 - up), PINK)
    b = trunk(c, t, (6, 13 - up, 30, 28 - up), B, S, PINK, 9, 22)
    c.e((9, 14 - up, 26, 19 - up), L, False, b)
    c.e((13, 24 - up, 22, 32 - up), cream, False, b)
    if st == 3:
        cape(c, "hamster", 14 - up)
    up = bob(t - 1)                            # 머리는 몸보다 조금 늦게 따라온다
    c.e((20, 5 - up, 27, 13 - up), S)
    h = c.e((18, 8 - up, 36, 24 - up), B)
    c.e((22, 7 - up, 27, 12 - up), PINK, False)
    k = (0, 1, 2, 3)[st]
    c.e((25 - k, 16 - up, 36, 25 - up), cream, False, h)
    if k:
        c.e((24 - k, 17 - up, 32, 24 + k - up), cream)
    c.eye(29, 13 - up, eye)
    c.r((36, 16 - up, 37, 17 - up), (214, 96, 110), True)
    c.l([(33, 20 - up), (35, 20 - up)], K)
    c.r((26, 19 - up, 28, 20 - up), PINK)
    if st == 2:
        c.l([(18, 11 - up), (35, 11 - up)], (80, 150, 220), 3, False, h)
        c.p([(18, 11 - up), (13, 8 - up), (14, 13 - up)], (80, 150, 220))
    if st == 3:
        crown(c, 23, 8 - up)
    return c.im


def penguin(st, t, eye):
    c = C()
    B, L = ((136, 150, 172), (170, 184, 204)) if st == 0 else ((44, 62, 110), (78, 104, 164))
    foot = (250, 160, 60)
    lean = sway(t)
    for x, lag, col in ((18, .5, (212, 128, 44)), (16, 0, foot)):
        dx, up = foot_at(t, lag)
        c.e((x + dx, 30 - up, x + 6 + dx, 33 - up), col)
    if st == 3:
        c.p([(14, 15), (22, 15), (16, 31), (5, 31)], CAPE["penguin"])
        c.l([(6, 30), (15, 30)], GOLD)
    c.p([(12, 24), (7, 29), (13, 29)], B)
    b = c.e((10, 5, 30, 30), B)
    c.e((12, 6, 21, 15), L, False, b)
    c.e((20, 14, 36, 34), WHT, False, b)
    c.e((21, 7, 34, 20), WHT, False, b)
    if st == 0:
        c.l([(19, 4), (18, 2)], K)
        c.l([(21, 4), (22, 1)], K)
    c.p([(29, 12), (36, 14), (29, 16)], foot)
    c.eye(24, 10, eye)
    c.r((23, 15, 25, 16), PINK)
    if st == 1:
        c.p([(12, 18), (30, 18), (30, 20), (12, 20)], RED)
        c.p([(13, 19), (17, 20), (11 - lean, 28), (7 - lean, 26)], RED)
    if st >= 2:
        c.p([(21, 7), (13, 3), (14, 6), (20, 9)], GOLD)
    if st == 2:
        c.p([(22, 6), (17, 0), (21, 2), (24, 6)], GOLD)
    if st == 3:
        crown(c, 17, 6)
    c.p([(16, 17), (20, 17), (19 + lean, 27), (15 + lean, 25)], L)
    return c.im


def monkey(st, t, eye):
    c = C()
    up, w = bob(t), sway(t)
    c.l([(9, 20 - up), (4, 18), (2, 13), (4 + w, 9), (7 + w, 10)], BR, 2, True)
    b = trunk(c, t, (7, 15 - up, 28, 26 - up), BR, (110, 66, 40), FACE, 8, 21)
    c.e((9, 16 - up, 23, 19 - up), BR2, False, b)
    c.e((13, 23 - up, 21, 30 - up), FACE, False, b)
    if st == 3:
        cape(c, "monkey", 15 - up)
    up = bob(t - 1)
    h = c.e((19, 3 - up, 36, 20 - up), BR)
    c.e((20, 4 - up, 31, 9 - up), BR2, False, h)
    c.e((28, 12 - up, 38, 20 - up), FACE)
    c.e((27, 8 - up, 38, 18 - up), FACE, False, h)
    c.e((17, 9 - up, 24, 17 - up), BR)
    c.e((19, 11 - up, 23, 16 - up), FACE, False)
    c.eye(30, 10 - up, eye)
    c.r((36, 14 - up, 36, 15 - up), BR)
    c.l([(33, 18 - up), (36, 18 - up)], K)
    c.r((28, 15 - up, 29, 16 - up), PINK)
    if st == 0:
        c.p([(25, 3 - up), (24, 0), (27, 2 - up), (28, 0), (28, 3 - up)], BR)
    if st == 1:
        c.p([(8, 14 - up), (14, 16 - up), (20, 13 - up), (19, 16 - up), (14, 19 - up), (9, 17 - up)], GOLD)
    if st >= 2:
        band = RED if st == 2 else GOLD
        c.l([(18, 8 - up), (35, 8 - up)], band, 2, False, h)
        if st == 2:
            c.p([(18, 8 - up), (12, 5 - up), (13, 10 - up)], RED)
        else:
            c.p([(26, 7 - up), (28, 3 - up), (30, 7 - up)], GOLD)
    return c.im


def rabbit(st, t, eye):
    """깡충깡충. 0 웅크림, 1 뛰어오름, 2 몸을 쭉 폄, 3 내려앉음"""
    c = C()
    B, S = (250, 246, 240), (224, 214, 212)
    long, y = (0, 1, 3, 1)[t % 4], (1, 0, -1, 0)[t % 4]
    c.e((3 - long // 2, 21 + y, 9 - long // 2, 27 + y), WHT)
    for a, col in ((3, S), (0, B)):                                # 먼 쪽 발, 가까운 쪽 발
        c.p([(24 + a, 25 + y), (28 + a, 25 + y), (29 + a + long * 2, 32), (25 + a + long * 2, 33)], col)
        if not a:
            b = c.e((7, 18 + y, 28 + long, 30 + y), B)
            c.e((8, 25 + y, 27, 36 + y), S, False, b)
            if st == 3:
                cape(c, "rabbit", 16 + y)
        c.e((7 + a - long, 22 + y, 15 + a - long, 31), col)
        c.e((6 + a - long * 2, 31, 16 + a - long * 2, 33), col)
    lay = (0, 2, 4, 2)[t % 4]                                      # 뛸 때 귀가 뒤로 눕는다
    c.p([(26, 11 + y), (20 - lay, 1 + lay + y), (23 - lay, 0 + lay + y), (30, 10 + y)], S)
    c.p([(23, 12 + y), (15 - lay, 3 + lay + y), (18 - lay, 1 + lay + y), (27, 10 + y)], B)
    c.l([(24, 10 + y), (18 - lay, 4 + lay + y)], PINK, 1)
    h = c.e((21, 8 + y, 37, 23 + y), B)
    c.e((21, 18 + y, 35, 26 + y), S, False, h)
    c.e((24, 14 + y, 38, 24 + y), WHT, False, h)
    c.eye(30, 12 + y, eye)
    c.r((36, 15 + y, 37, 16 + y), PINK, True)
    c.l([(33, 19 + y), (35, 19 + y)], K)
    c.r((27, 17 + y, 29, 18 + y), PINK)
    if st == 1:
        c.p([(33, 21 + y), (36, 19 + y), (37, 28 + y)], (246, 140, 50))
        c.p([(34, 20 + y), (32, 17 + y), (35, 18 + y), (37, 16 + y), (37, 20 + y)], (84, 176, 88))
    if st == 2:
        c.r((25, 1 + y, 33, 7 + y), (52, 48, 78), True)
        c.r((25, 5 + y, 33, 6 + y), RED)
        c.r((22, 8 + y, 36, 9 + y), (52, 48, 78), True)
    if st == 3:
        crown(c, 25, 9 + y)
    return c.im


def cat(st, t, eye):
    c = C()
    B, L, S = (238, 156, 78), (250, 186, 116), (200, 112, 48)
    up, boot = bob(t), (150, 84, 50) if st == 2 else WHT
    w = sway(t)
    c.l([(9, 20 - up), (5, 18), (3, 14), (3 + w // 2, 9), (5 + w, 5)], B, 2, True)
    b = trunk(c, t, (7, 17 - up, 28, 27 - up), B, S, boot, 8, 22)
    c.e((13, 24 - up, 21, 32 - up), WHT, False, b)
    for x in (11, 14, 17):
        c.l([(x, 17 - up), (x - 1, 21 - up)], S, clip=b)
    if st == 3:
        cape(c, "cat", 16 - up)
    up = bob(t - 1)
    c.p([(22, 11 - up), (19, 2 - up), (28, 7 - up)], B)
    c.p([(23, 9 - up), (21, 5 - up), (26, 7 - up)], PINK, False)
    c.p([(29, 8 - up), (33, 2 - up), (35, 10 - up)], B)
    h = c.e((20, 6 - up, 37, 22 - up), B)
    c.e((25, 15 - up, 39, 25 - up), WHT, False, h)
    c.p([(32, 5 - up), (38, 5 - up), (38, 18 - up), (34, 16 - up)], WHT, False, h)      # 콧등의 흰 줄
    c.l([(23, 8 - up), (24, 11 - up)], S, clip=h)
    c.l([(27, 6 - up), (27, 9 - up)], S, clip=h)
    c.e((27, 10 - up, 34, 17 - up), L, False, h)
    if eye == "open":
        big_eye(c, 29, 11 - up)
    else:
        c.eye(30, 12 - up, eye)
    c.r((36, 15 - up, 37, 16 - up), PINK, True)
    c.l([(32, 18 - up), (33, 19 - up), (35, 19 - up), (36, 18 - up)], K)
    c.l([(25, 18 - up), (28, 18 - up)], (150, 146, 160))
    c.l([(25, 20 - up), (28, 19 - up)], (150, 146, 160))
    if st == 1:
        collar(c, 22 - up)
    if st == 2:
        c.p([(22, 7 - up), (24, 1), (32, 1), (34, 7 - up)], (96, 60, 44))
        c.r((24, 5 - up, 32, 6 - up), GOLD)
        c.r((19, 8 - up, 37, 9 - up), (96, 60, 44), True)
        c.p([(25, 6 - up), (18, 1), (17, 3), (22, 7 - up)], WHT)
    if st == 3:
        crown(c, 23, 7 - up)
    return c.im


def squirrel(st, t, eye):
    c = C()
    B, L, S, cream = (192, 116, 64), (226, 158, 100), (112, 62, 38), (255, 238, 212)
    up, w = bob(t), sway(t) // 2
    m = c.part(lambda d: (d.ellipse((1, 4 + w, 13, 17 + w), fill=255), d.ellipse((2, 10, 12, 27), fill=255)), B)
    c.l([(5, 24), (5, 12), (7, 8 + w)], S, 2, clip=m)
    c.l([(9, 25), (9, 14), (10, 10 + w)], L, 2, clip=m)
    b = trunk(c, t, (9, 17 - up, 29, 27 - up), B, S, L, 10, 22)
    c.e((15, 24 - up, 21, 32 - up), cream, False, b)
    c.l([(10, 20 - up), (24, 18 - up)], S, 1, clip=b)              # 등의 줄무늬
    c.l([(10, 21 - up), (24, 19 - up)], cream, 1, clip=b)
    c.l([(10, 22 - up), (24, 20 - up)], S, 1, clip=b)
    if st == 3:
        cape(c, "squirrel", 16 - up)
    up = bob(t - 1)
    c.p([(22, 11 - up), (21, 3 - up), (27, 8 - up)], B)
    c.p([(23, 9 - up), (22, 5 - up), (25, 8 - up)], PINK, False)
    h = c.e((20, 7 - up, 37, 22 - up), B)
    c.e((22, 8 - up, 33, 13 - up), L, False, h)
    c.e((24, 15 - up, 38, 25 - up), cream, False, h)
    c.e((27, 10 - up, 34, 17 - up), cream, False, h)
    c.l([(20, 14 - up), (27, 13 - up)], S, clip=h)
    c.eye(30, 12 - up, eye)
    c.r((36, 15 - up, 37, 16 - up), S, True)
    c.l([(33, 19 - up), (35, 19 - up)], K)
    c.r((26, 17 - up, 28, 18 - up), PINK)
    if st == 1:                                                    # 도토리를 물고 간다
        c.e((33, 19 - up, 38, 25 - up), (214, 150, 74))
        c.p([(32, 21 - up), (33, 18 - up), (38, 18 - up), (38, 21 - up)], S)
    if st == 2:
        c.p([(20, 9 - up), (24, 2 - up), (30, 1), (36, 9 - up)], (74, 140, 78))
        c.r((20, 8 - up, 36, 9 - up), (46, 100, 62))
        c.p([(26, 6 - up), (19, 1), (19, 4), (24, 8 - up)], RED)
    if st == 3:
        crown(c, 23, 8 - up)
    return c.im


SIDE = {"hamster": hamster, "penguin": penguin, "monkey": monkey, "rabbit": rabbit, "cat": cat, "squirrel": squirrel}
