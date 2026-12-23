"""걸어갈 때의 옆모습. 오른쪽으로 걷고, t(0~3)는 발걸음 네 장면이다. 색은 pets.py의 원래 색과 같아야 색 바꾸기가 된다."""
from canvas import BR, BR2, C, FACE, GOLD, K, PINK, RED, WHT, big_eye, crown

STEP = (-3, 0), (0, 2), (3, 0), (0, 0)     # 장면마다 발의 (앞뒤, 들어 올린 높이)
STRIDE = 3                                 # 한 장면 동안 나아가는 칸 수. 발이 미끄러져 보이지 않는다
HOP = 20                                   # 토끼가 한 번 뛰는 칸 수
CAPE = {"hamster": RED, "monkey": RED, "rabbit": (70, 84, 170), "cat": (150, 60, 120), "squirrel": (40, 120, 96), "penguin": (120, 72, 180)}


def leg(c, x, phase, col, top=26, w=4, sock=None):
    dx, up = STEP[phase % 4]
    c.p([(x, top), (x + w - 1, top), (x + w - 1 + dx, 33 - up), (x + dx, 33 - up)], col)
    c.r((x + dx, 32 - up, x + w + dx, 33 - up), sock or col, True)


def legs(c, t, back, front, col, far, sock=None, near=True):
    """네 발. 대각선끼리 함께 움직인다. near가 아니면 몸 뒤로 보이는 두 발"""
    if near:
        leg(c, back, t, col, sock=sock)
        leg(c, front, t + 2, col, sock=sock)
    else:
        leg(c, back + 3, t + 2, far, sock=sock)
        leg(c, front + 3, t, far, sock=sock)


def cape(c, pet, y=17):
    c.p([(24, y), (13, y + 1), (4, y + 8), (6, y + 12), (22, y + 9)], CAPE[pet])
    c.l([(5, y + 10), (20, y + 8)], GOLD)


def collar(c, y=22):
    c.l([(20, y - 1), (26, y + 2)], RED, 2, True)
    c.e((23, y + 1, 27, y + 5), GOLD)


def hamster(st, t, eye):
    c = C()
    B, L, S, cream = (240, 172, 98), (250, 196, 130), (206, 126, 62), (255, 246, 228)
    up = t % 2
    legs(c, t, 9, 22, S, S, PINK, False)
    c.e((3, 23 - up, 7, 27 - up), PINK)
    b = c.e((5, 10 - up, 31, 31 - up), B)
    c.e((8, 11 - up, 27, 19 - up), L, False, b)
    c.e((10, 23 - up, 30, 37 - up), cream, False, b)
    if st == 3:
        cape(c, "hamster", 14 - up)
    legs(c, t, 9, 21, L, S, PINK)
    c.e((20, 5 - up, 27, 13 - up), S)
    h = c.e((17, 8 - up, 36, 26 - up), B)
    c.e((22, 7 - up, 27, 12 - up), PINK, False)
    k = (0, 1, 2, 3)[st]
    c.e((24 - k, 17 - up, 36, 26 - up), cream, False, h)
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
    lean = (0, 1, 0, -1)[t % 4]                # 뒤뚱뒤뚱
    leg(c, 20, t + 2, foot, 28, 4)
    if st == 3:
        c.p([(14, 15), (22, 15), (16, 31), (5, 31)], CAPE["penguin"])
        c.l([(6, 30), (15, 30)], GOLD)
    c.p([(12, 26), (7, 31), (13, 31)], B)
    b = c.e((10, 5, 30, 32), B)
    c.e((12, 6, 21, 15), L, False, b)
    c.e((20, 14, 36, 34), WHT, False, b)
    c.e((21, 7, 34, 20), WHT, False, b)
    leg(c, 17, t, foot, 30, 4)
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
    c.p([(16, 17), (20, 17), (19 + lean * 3, 27), (15 + lean * 3, 25)], L)
    return c.im


def monkey(st, t, eye):
    c = C()
    up = t % 2
    c.l([(9, 21 - up), (4, 19), (2, 13), (5, 9), (8, 11)], BR, 2, True)
    legs(c, t, 9, 21, BR, BR, FACE, False)
    b = c.e((6, 15 - up, 28, 28 - up), BR)
    c.e((8, 16 - up, 24, 21 - up), BR2, False, b)
    c.e((11, 24 - up, 26, 32 - up), FACE, False, b)
    if st == 3:
        cape(c, "monkey", 15 - up)
    legs(c, t, 8, 21, BR2, BR, FACE)
    h = c.e((18, 3 - up, 36, 21 - up), BR)
    c.e((20, 4 - up, 31, 9 - up), BR2, False, h)
    c.e((27, 12 - up, 38, 21 - up), FACE)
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
            b = c.e((6, 16 + y, 28 + long, 31 + y), B)
            c.e((8, 25 + y, 27, 36 + y), S, False, b)
            if st == 3:
                cape(c, "rabbit", 16 + y)
        c.e((7 + a - long, 22 + y, 17 + a - long, 32), col)
        c.e((6 + a - long * 2, 30, 17 + a - long * 2, 33), col)
    lay = (0, 2, 4, 2)[t % 4]                                      # 뛸 때 귀가 뒤로 눕는다
    c.p([(26, 11 + y), (20 - lay, 1 + lay + y), (23 - lay, 0 + lay + y), (30, 10 + y)], S)
    c.p([(23, 12 + y), (15 - lay, 3 + lay + y), (18 - lay, 1 + lay + y), (27, 10 + y)], B)
    c.l([(24, 10 + y), (18 - lay, 4 + lay + y)], PINK, 1)
    h = c.e((20, 8 + y, 37, 24 + y), B)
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
    up, boot = t % 2, (150, 84, 50) if st == 2 else WHT
    sway = (0, 1, 0, -1)[t % 4]
    c.l([(9, 20), (5, 17), (3, 12), (4 + sway, 6)], B, 3, True)
    c.l([(2, 13), (5, 13)], S)
    c.l([(2, 10), (5, 10)], S)
    legs(c, t, 8, 21, S, S, boot, False)
    b = c.e((6, 15 - up, 29, 28 - up), B)
    c.e((9, 24 - up, 30, 33 - up), WHT, False, b)
    for x in (11, 15, 19):
        c.l([(x, 15 - up), (x - 1, 20 - up)], S, clip=b)
    c.l([(9, 17 - up), (9, 18 - up)], L, clip=b)
    if st == 3:
        cape(c, "cat", 16 - up)
    legs(c, t, 7, 21, B, S, boot)
    c.p([(22, 11 - up), (19, 2 - up), (28, 7 - up)], B)
    c.p([(23, 9 - up), (21, 5 - up), (26, 7 - up)], PINK, False)
    c.p([(29, 8 - up), (33, 2 - up), (35, 10 - up)], B)
    h = c.e((19, 6 - up, 37, 23 - up), B)
    c.e((24, 15 - up, 39, 25 - up), WHT, False, h)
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
    up, sway = t % 2, (0, 1, 0, -1)[t % 4]
    m = c.part(lambda d: (d.ellipse((1, 4 + sway, 13, 17 + sway), fill=255), d.ellipse((2, 10, 12, 27), fill=255)), B)
    c.l([(5, 24), (5, 12), (7, 8 + sway)], S, 2, clip=m)
    c.l([(9, 25), (9, 14), (10, 10 + sway)], L, 2, clip=m)
    legs(c, t, 10, 22, S, S, None, False)
    b = c.e((8, 16 - up, 30, 28 - up), B)
    c.e((12, 24 - up, 30, 33 - up), cream, False, b)
    c.l([(10, 20 - up), (24, 18 - up)], S, 1, clip=b)              # 등의 줄무늬
    c.l([(10, 21 - up), (24, 19 - up)], cream, 1, clip=b)
    c.l([(10, 22 - up), (24, 20 - up)], S, 1, clip=b)
    if st == 3:
        cape(c, "squirrel", 16 - up)
    legs(c, t, 10, 22, L, S)
    c.p([(22, 11 - up), (21, 3 - up), (27, 8 - up)], B)
    c.p([(23, 9 - up), (22, 5 - up), (25, 8 - up)], PINK, False)
    h = c.e((19, 7 - up, 37, 23 - up), B)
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
