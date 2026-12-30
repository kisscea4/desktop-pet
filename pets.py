"""고래 말고 다른 동물들의 도트 그림. 모두 고래와 같은 크기(40x36칸)이고 오른쪽을 본다. stage: 0~3"""
from PIL import Image

try:
    import traced                              # 사용자가 준 그림에서 딴 동물들. 공유용 폴더에는 없다
except ImportError:
    traced = None
import look
import run
import walk
from canvas import BR, BR2, C, FACE, GOLD, GOLD2, H, K, PINK, RED, W, WHT, big_eye, crown


def bee(st, t, eye, pose):
    c=C(); Y,Y2,D=(255,208,64),(255,232,134),(74,52,48); up=t%2 if pose != "rest" else 1
    if st==3: c.p([(6,15),(18,13),(14,31),(2,29)],RED); c.l([(3,28),(13,30)],GOLD)
    for b in ((9,3+up*3,18,15),(16,1+up*3,25,14)): m=c.e(b,(196,232,252)); c.l([(b[0]+3,b[1]+3),(b[0]+4,b[1]+2)],WHT)
    if st: c.p([(7,22),(3,20),(3,21)],D)
    b=c.e((7,13,33,31),Y); c.e((12,14,28,19),Y2,False,b)
    for x in (10,17): c.p([(x,12),(x+2,12),(x+2,32),(x,32)],D,False,b)
    c.e((22,14,32,30),Y,False,b); c.r((24,14,30,15),Y2,clip=b)
    if st<3: c.l([(26,13),(27,10),(29,9)],K); c.l([(30,14),(32,11),(34,11)],K); c.r((29,8,30,9),K); c.r((34,10,35,11),K)
    if st==1: c.e((15,24,21,30),(214,120,60)); c.r((16,25,20,26),GOLD)          # 꿀단지
    if st==2:
        h=c.p([(20,20),(21,14),(25,11),(30,12),(33,16),(33,18)],(176,190,208)); c.l([(23,14),(26,12)],WHT); c.p([(25,10),(22,6),(27,7),(27,10)],RED)
        c.p([(21,27),(38,27),(21,29)],(214,224,236)); c.p([(21,25),(23,25),(23,31),(21,31)],GOLD)
    if st==3: crown(c,22,13)
    c.eye(28,20,eye); c.r((24,25,26,26),PINK); c.l([(30,26),(31,26)],K)
    for x in (13,18,23): c.r((x,31+0,x,32),K)
    return c.im


def hamster(st, t, eye, pose):
    c=C(); B,S,L,B2=(240,172,98),(206,126,62),(255,246,228),(250,196,130); s=t%2
    if st==3: c.p([(8,20),(32,20),(37,33),(3,33)],RED); c.l([(5,32),(35,32)],WHT)
    c.e((11,30-s,18,33),PINK); c.e((22,30-(1-s),29,33),PINK)
    c.e((7,5,14,13),S); c.e((9,7,13,12),PINK,False); c.e((26,5,33,13),S); c.e((27,7,31,12),PINK,False)
    b=c.e((6,8,34,32),B); c.e((9,9,31,17),B2,False,b); c.p([(18,8),(22,8),(20,14)],S,False,b)
    c.e((12,18,28,36),L,False,b)
    k=(0,1,2,4)[st]
    if k: c.e((8-k,18,17,24+k),L); c.e((23,18,32+k,24+k),L); c.e((13,17,27,25+k//2),L,False)
    else: c.e((10,17,30,25),L,False,b)
    c.eye(12,14,eye); c.eye(26,14,eye)
    c.r((19,18,21,18),(214,96,110)); c.r((20,19,20,19),(214,96,110)); c.l([(18,21),(19,21),(20,20),(21,21),(22,21)],K)
    c.r((10-k//2,20,12-k//2,21),PINK); c.r((28+k//2,20,30+k//2,21),PINK)
    if st in (1,2): c.p([(20,23),(23,28),(20,32),(17,28)],(92,84,92)); c.l([(20,25),(20,30)],WHT)
    c.e((13,26,17,29),B2); c.e((23,26,27,29),B2)
    if st==2: c.l([(8,11),(32,11)],(80,150,220),3,False,b); c.p([(7,11),(2,8),(3,13)],(80,150,220))
    if st==3: crown(c,15,8)
    return c.im


def penguin(st, t, eye, pose):
    c=C(); B,B2=((136,150,172),(170,184,204)) if st==0 else ((44,62,110),(78,104,164)); s=t%2
    if st==3: c.p([(11,16),(26,16),(28,31),(5,31)],(120,72,180)); c.l([(6,30),(12,30)],GOLD)
    c.e((12,30-s,19,33),(250,160,60)); c.e((21,30-(1-s),28,33),(250,160,60))
    b=c.e((9,5,31,32),B); c.e((11,6,22,15),B2,False,b)
    c.e((16,15,33,34),WHT,False,b); c.e((18,8,33,20),WHT,False,b)
    if st==0: c.l([(18,4),(17,2)],K); c.l([(20,4),(21,1)],K); c.l([(22,4),(24,3)],K)
    c.p([(10,17),(6,23+s),(7,26),(12,23)],B)
    c.p([(30,14),(35,15),(30,17)],(250,160,60)); c.eye(25,11,eye); c.r((22,16,24,17),PINK)
    if st==1: c.p([(12,19),(31,19),(31,21),(12,21)],RED); c.p([(13,20),(17,20),(16,28),(12,28)],RED); c.r((12,27,16,27),WHT)
    if st>=2: c.p([(20,7),(12,3),(13,6),(19,9)],GOLD); c.p([(21,6),(16,0),(20,2),(23,6)],GOLD) if st==2 else None
    if st==2: c.p([(13,18),(29,19),(28,20),(14,20)],GOLD,False,b)
    if st==3: crown(c,16,6,11); c.p([(13,17),(30,19),(29,21),(14,20)],GOLD,False,b)
    return c.im


def monkey(st, t, eye, pose):
    c=C(); s=t%2
    # 꼬리
    c.l([(12,28),(6,28),(3,24),(4,19),(8,18)],BR,2,True)
    if st==3: c.p([(12,20),(22,20),(20,33),(7,33)],RED); c.l([(8,32),(18,32)],GOLD)
    if pose == "climb":
        c.e((13,18,27,32),BR)
        c.p([(22,21),(34,17-s*4),(35,20-s*4),(24,25)],BR2); c.p([(22,28),(33,30-(1-s)*3),(33,33-(1-s)*3),(22,31)],BR2)
    else:
        c.e((13,29-s,19,33),BR2); c.e((21,29-(1-s),27,33),BR2)
        c.e((12,18,28,32),BR); c.e((17,22,27,32),FACE,False)
    c.e((5,8,12,16),BR); c.e((7,10,11,15),FACE,False); c.e((28,8,35,16),BR); c.e((30,10,33,15),FACE,False)
    b=c.e((9,3,31,22),BR); c.e((12,4,24,10),BR2,False,b)
    c.e((14,8,23,17),FACE,False,b); c.e((21,8,30,17),FACE,False,b); c.e((14,13,30,21),FACE,False,b)
    c.eye(18,11,eye); c.eye(25,11,eye); c.r((15,16,16,17),PINK); c.r((28,16,29,17),PINK); c.l([(21,18),(22,19),(24,19),(25,18)],K); c.r((22,15,23,15),BR)
    if st==0: c.p([(19,3),(18,0),(21,2),(22,0),(22,3)],BR)
    if (st==1 and pose != "climb") or pose == "hold": c.p([(29,30),(34,28),(36,22),(38,24),(37,29),(32,33)],GOLD); c.r((36,21,36,22),(110,74,40))
    if st==2: c.l([(10,8),(30,8)],RED,2,False,b); c.p([(10,8),(5,5),(6,9)],RED)
    if st==3:
        c.l([(10,7),(30,7)],GOLD,2,False,b); c.p([(18,6),(20,3),(21,6)],GOLD); 
        if pose not in ("climb", "run"): c.l([(35,8),(35,33)],RED,2,True); c.r((34,8,36,10),GOLD); c.r((34,31,36,33),GOLD)
    if st and pose != "climb": c.e((27,23,32,28),BR2)
    return c.im


def rabbit(st, t, eye, pose):
    c = C()
    B, S, s = (250, 246, 240), (224, 214, 212), t % 2
    if st == 3:
        c.p([(12, 21), (28, 21), (35, 33), (5, 33)], (70, 84, 170))
        c.l([(7, 32), (33, 32)], GOLD)
        for x, y in ((9, 28), (31, 28)):
            c.r((x, y, x, y), GOLD)
    c.e((6, 25, 12, 31), WHT)
    ear = 1 if eye == "closed" else 0
    for a, b in (((12, 0 + ear * 2, 17, 15), (14, 3 + ear * 2, 15, 13)), ((23, 0 + ear * 2, 28, 15), (25, 3 + ear * 2, 26, 13))):
        c.e(a, B)
        c.r(b, PINK)
    c.e((12, 30 - s, 19, 33), B)
    c.e((21, 30 - (1 - s), 28, 33), B)
    b = c.e((11, 20, 29, 32), B)
    c.e((15, 23, 25, 34), WHT, False, b)
    b = c.e((8, 10, 32, 26), B)
    c.p([(9, 22), (31, 22), (26, 27), (14, 27)], S, False, b)
    c.e((10, 10, 30, 24), B, False, b)
    c.eye(13, 15, eye)
    c.eye(25, 15, eye)
    c.r((19, 18, 21, 18), PINK)
    c.r((20, 19, 20, 19), PINK)
    c.l([(18, 21), (19, 21), (20, 20), (21, 21), (22, 21)], K)
    c.r((10, 19, 12, 20), PINK)
    c.r((28, 19, 30, 20), PINK)
    if st == 1 and pose == "":
        c.p([(20, 33), (17, 26), (23, 26)], (246, 140, 50))
        c.l([(19, 28), (20, 28)], (214, 104, 34))
        c.p([(18, 25), (17, 23), (20, 25), (22, 23), (22, 25)], (84, 176, 88))
    if st == 2:
        c.r((15, 3, 25, 9), (52, 48, 78), True)
        c.r((15, 7, 25, 8), RED)
        c.r((12, 10, 28, 11), (52, 48, 78), True)
        c.p([(17, 25), (20, 26), (23, 25), (23, 28), (20, 27), (17, 28)], RED)
    if st == 3:
        crown(c, 15, 10)
    c.e((12, 25, 16, 28), B)
    c.e((24, 25, 28, 28), B)
    return c.im


def cat(st, t, eye, pose):
    c = C()
    B, L, S, s = (238, 156, 78), (250, 186, 116), (200, 112, 48), t % 2
    low = 3 if pose == "crouch" else 0         # 사냥감을 노릴 때 몸을 낮춘다
    if st == 3:
        c.p([(12, 21), (28, 21), (35, 33), (5, 33)], (150, 60, 120))
        c.l([(7, 32), (33, 32)], GOLD)
    tail = [(11, 30), (6, 30), (3, 27), (3, 22), (5 + s, 19)] if pose != "crouch" else [(11, 30), (6, 29), (4, 25), (3 + s * 3, 20)]
    c.l(tail, B, 3, True)
    for x, y in ((2, 23), (2, 26)):
        c.l([(x, y), (x + 3, y)], S)
    b = c.e((10, 19 + low, 30, 33), B)
    for y in (24, 27):
        c.l([(10, y), (13, y)], S, clip=b)
        c.l([(27, y), (30, y)], S, clip=b)
    c.e((14, 20 + low, 26, 35), WHT, False, b)
    # 귀는 살짝 옆으로 눕는다
    c.p([(9, 14 + low), (5, 5 + low), (17, 9 + low)], B)
    c.p([(31, 14 + low), (35, 5 + low), (23, 9 + low)], B)
    c.p([(10, 12 + low), (7, 7 + low), (13, 9 + low)], PINK, False)
    c.p([(30, 12 + low), (33, 7 + low), (27, 9 + low)], PINK, False)
    b = c.e((7, 8 + low, 33, 26 + low), WHT)
    c.p([(5, 6 + low), (18, 6 + low), (18, 11 + low), (14, 18 + low), (5, 20 + low)], B, False, b)      # 이마 가운데와 볼은 흰색
    c.p([(35, 6 + low), (22, 6 + low), (22, 11 + low), (26, 18 + low), (35, 20 + low)], B, False, b)
    for x in (12, 27):
        c.l([(x, 9 + low), (x + 1, 11 + low)], S, clip=b)
    c.l([(9, 14 + low), (11, 14 + low)], L, clip=b)
    c.l([(29, 14 + low), (31, 14 + low)], L, clip=b)
    for x in (12, 25):
        c.e((x - 2, 12 + low, x + 5, 19 + low), L, False, b)       # 눈가는 조금 밝게
        if eye == "open":
            big_eye(c, x, 13 + low)
        else:
            c.eye(x + (x > 20), 14 + low, eye)
    c.r((19, 18 + low, 21, 18 + low), PINK)
    c.r((20, 19 + low, 20, 19 + low), PINK)
    c.l([(17, 20 + low), (18, 21 + low), (19, 21 + low), (20, 20 + low), (21, 21 + low), (22, 21 + low), (23, 20 + low)], K)
    for x in (5, 32):                          # 수염
        c.l([(x, 19 + low), (x + 3, 20 + low)] if x == 5 else [(x, 20 + low), (x + 3, 19 + low)], (150, 146, 160))
        c.l([(x, 22 + low), (x + 3, 22 + low)], (150, 146, 160))
    if st == 1:
        c.l([(13, 26 + low), (27, 26 + low)], RED, 2, True)
        c.e((18, 26 + low, 22, 30 + low), GOLD)
        c.r((20, 28 + low, 20, 29 + low), K)
    if st == 2:
        c.p([(12, 9 + low), (15, 2 + low), (25, 2 + low), (28, 9 + low)], (96, 60, 44))
        c.r((14, 7 + low, 26, 8 + low), GOLD)
        c.r((7, 10 + low, 33, 11 + low), (96, 60, 44), True)
        c.p([(25, 7 + low), (30, 1 + low), (33, 2 + low), (28, 7 + low)], WHT)
    if st == 3:
        crown(c, 15, 9 + low)
    paw, high = ((150, 84, 50), 28) if st == 2 else (WHT, 30)              # 장화 또는 흰 양말
    for x, up in ((13, s), (21, 1 - s)):
        if pose == "hug":
            c.e((x - 2 if x == 13 else x + 1, 25, x + 3 if x == 13 else x + 6, 29), paw)
        else:
            c.e((x, high - up, x + 6, 33 - up), paw)
            if st == 2:
                c.l([(x + 1, high + 1 - up), (x + 5, high + 1 - up)], GOLD)
            elif pose == "":
                c.r((x + 3, 32 - up, x + 3, 33 - up), (214, 206, 214))
    return c.im


def squirrel(st, t, eye, pose):
    c = C()
    B, L, S, CR, s = (192, 116, 64), (226, 158, 100), (112, 62, 38), (255, 238, 212), t % 2
    # 머리보다 높이 말린 큰 꼬리
    m = c.part(lambda d: (d.ellipse((1, 5 + s, 13, 19 + s), fill=255), d.ellipse((2, 12, 15, 32), fill=255)), B)
    c.l([(5, 28), (5, 14), (7, 9 + s)], S, 2, clip=m)
    c.l([(9, 30), (9, 16), (10, 11 + s)], L, 2, clip=m)
    if st == 3:
        c.p([(15, 21), (30, 21), (36, 33), (10, 33)], (40, 120, 96))
        c.l([(12, 32), (34, 32)], GOLD)
    b = c.e((13, 19, 31, 33), B)
    c.l([(15, 21), (14, 31)], S, 2, clip=b)
    c.e((17, 20, 28, 35), CR, False, b)
    c.e((14, 30 - s, 20, 33), L)
    c.e((23, 30 - (1 - s), 29, 33), L)
    for q, r in ((((12, 11), (12, 4), (18, 8)), ((13, 9), (13, 6), (16, 8))), (((32, 11), (32, 4), (26, 8)), ((31, 9), (31, 6), (28, 8)))):
        c.p(q, B)
        c.p(r, PINK, False)
    b = c.e((10, 7, 34, 25), B)
    c.e((14, 8, 30, 14), L, False, b)
    c.l([(21, 7), (21, 12)], S, 1, clip=b)     # 이마와 눈가의 줄무늬
    c.l([(23, 7), (23, 12)], S, 1, clip=b)
    k = 3 if pose == "full" else 1 if st == 1 else 0
    if pose == "full":
        c.e((8, 16, 19, 25), CR)
        c.e((25, 16, 36, 25), CR)
        c.e((16, 16, 28, 25), CR, False)
    else:
        c.e((11, 16, 33, 28), CR, False, b)
    for x, d in ((10, 1), (34, -1)):
        c.l([(x, 13), (x + 3 * d, 13)], CR, clip=b)
        c.l([(x, 15), (x + 3 * d, 15)], S, clip=b)
    for x in (13, 25):                         # 밝은 눈가
        c.e((x, 11, x + 6, 18), CR, False, b)
    c.eye(15, 13, eye)
    c.eye(27, 13, eye)
    c.r((21, 17, 23, 17), S)
    c.r((22, 18, 22, 18), S)
    c.l([(20, 20), (21, 20), (22, 19), (23, 20), (24, 20)], K)
    c.r((21, 21, 23, 22), WHT)
    c.r((12 - k, 18, 14 - k, 19), PINK)
    c.r((30 + k, 18, 32 + k, 19), PINK)
    if st == 2:
        c.p([(13, 9), (16, 3), (24, 1), (31, 9)], (74, 140, 78))
        c.r((13, 8, 31, 9), (46, 100, 62))
        c.p([(27, 7), (31, 0), (32, 3), (29, 8)], RED)
        c.p([(18, 25), (26, 25), (22, 29)], (74, 140, 78))
    if st == 3:
        crown(c, 17, 8)
    if pose == "juggle":                       # 앞발을 번갈아 든다
        c.e((11, 21 - s * 2, 15, 25 - s * 2), L)
        c.e((29, 21 - (1 - s) * 2, 33, 25 - (1 - s) * 2), L)
    else:
        if st == 1 and pose == "":
            c.e((18, 24, 26, 32), (214, 150, 74))
            c.p([(17, 26), (18, 23), (26, 23), (27, 26)], S)
            c.l([(22, 22), (22, 21)], S)
        c.e((15, 25, 19, 28), L)
        c.e((25, 25, 29, 28), L)
    return c.im


# 이름, 그리기, 단계 이름, 재주 이름, 다 했을 때 뿌리는 것
PETS = {
    "whale": ("고래", None, ("아기 고래", "뿔 고래", "대왕 고래", "전설 고래"), "파도 타고 점프", "물 뿜기"),
    "bee": ("벌", bee, ("아기 벌", "일벌", "기사 벌", "여왕벌"), "8자 비행", "꿀 뿌리기"),
    "hamster": ("햄스터", hamster, ("아기 햄스터", "씨앗 부자", "모험가 햄스터", "햄스터 왕"), "쳇바퀴 굴리기", "씨앗 뿌리기"),
    "penguin": ("펭귄", penguin, ("솜털 펭귄", "목도리 펭귄", "황금 깃 펭귄", "황제 펭귄"), "배로 미끄러지기", "물고기 뿌리기"),
    "monkey": ("원숭이", monkey, ("아기 원숭이", "바나나 원숭이", "무술 원숭이", "원숭이 왕"), "나무 타기", "바나나 뿌리기"),
    "rabbit": ("토끼", rabbit, ("아기 토끼", "당근 토끼", "마술사 토끼", "달토끼 왕"), "당근 뽑기", "당근 뿌리기"),
    "cat": ("고양이", cat, ("아기 고양이", "방울 고양이", "장화 신은 고양이", "고양이 왕"), "실뭉치 잡기", "실뭉치 뿌리기"),
    "squirrel": ("다람쥐", squirrel, ("아기 다람쥐", "도토리 다람쥐", "숲지기 다람쥐", "다람쥐 왕"), "도토리 저글링", "도토리 뿌리기"),
}

# 색 이름: (표시할 이름, 몸, 밝은 곳, 어두운 곳). 첫 번째가 그림에 쓰인 원래 색이다. 고래 색은 sprite.THEMES에 있다
COLORS = {
    "bee": {"yellow": ("노랑", (255, 208, 64), (255, 232, 134), (224, 150, 40)),
            "pink": ("분홍", (250, 160, 190), (255, 204, 220), (214, 98, 142)),
            "sky": ("하늘", (134, 200, 246), (190, 228, 255), (74, 140, 200)),
            "mint": ("민트", (120, 214, 190), (180, 240, 222), (52, 154, 138)),
            "purple": ("보라", (180, 156, 238), (214, 198, 252), (113, 84, 188))},
    "hamster": {"cheese": ("치즈", (240, 172, 98), (250, 196, 130), (206, 126, 62)),
                "gray": ("회색", (164, 168, 182), (194, 198, 210), (118, 122, 140)),
                "cream": ("크림", (246, 226, 192), (255, 240, 214), (214, 180, 136)),
                "choco": ("초코", (150, 104, 80), (182, 134, 106), (108, 70, 54)),
                "pink": ("분홍", (246, 168, 188), (255, 202, 214), (214, 112, 142))},
    "penguin": {"navy": ("남색", (44, 62, 110), (78, 104, 164), (34, 48, 92)),
                "black": ("검정", (52, 52, 64), (92, 92, 110), (34, 32, 52)),
                "sky": ("하늘", (96, 166, 226), (150, 204, 246), (56, 112, 176)),
                "pink": ("분홍", (236, 126, 164), (250, 172, 198), (190, 80, 122)),
                "purple": ("보라", (126, 98, 200), (166, 142, 230), (88, 64, 156))},
    "monkey": {"brown": ("갈색", (150, 92, 56), (186, 124, 80), (110, 66, 40)),
               "gold": ("금색", (226, 160, 62), (246, 194, 104), (176, 114, 36)),
               "gray": ("회색", (124, 126, 142), (160, 162, 178), (88, 90, 108)),
               "choco": ("초코", (98, 64, 54), (132, 92, 78), (68, 44, 40)),
               "pink": ("분홍", (228, 128, 160), (246, 170, 194), (186, 84, 122))},
    "rabbit": {"white": ("흰색", (250, 246, 240), (255, 255, 255), (224, 214, 212)),
               "gray": ("회색", (182, 186, 200), (214, 218, 228), (146, 150, 168)),
               "brown": ("갈색", (204, 160, 120), (228, 192, 156), (164, 120, 84)),
               "pink": ("분홍", (252, 200, 216), (255, 224, 234), (230, 156, 182)),
               "sky": ("하늘", (184, 216, 246), (214, 234, 252), (138, 178, 222))},
    "cat": {"cheese": ("치즈", (238, 156, 78), (250, 186, 116), (200, 112, 48)),
            "gray": ("회색", (150, 156, 174), (184, 190, 206), (104, 110, 130)),
            "black": ("검정", (66, 64, 80), (100, 98, 118), (40, 38, 56)),
            "cream": ("크림", (244, 214, 170), (254, 234, 202), (212, 170, 120)),
            "pink": ("분홍", (246, 164, 188), (255, 200, 214), (212, 108, 142))},
    "squirrel": {"brown": ("갈색", (192, 116, 64), (226, 158, 100), (112, 62, 38)),
                 "gray": ("회색", (136, 142, 160), (176, 182, 198), (78, 84, 104)),
                 "red": ("빨강", (214, 88, 58), (242, 138, 98), (130, 42, 34)),
                 "choco": ("초코", (112, 76, 64), (152, 110, 92), (62, 40, 38)),
                 "pink": ("분홍", (240, 150, 178), (252, 192, 208), (184, 84, 122))},
}
FLUFF = (136, 150, 172), (170, 184, 204)       # 아기 펭귄의 솜털


if traced:                                     # 그림 그대로가 첫 색이고, 예전 첫 색은 고를 수 있게 남긴다
    COLORS["rabbit"] = {"white": ("원본", (212, 144, 82), (232, 180, 130), (164, 98, 60)), "snow": COLORS["rabbit"]["white"], **{k: v for k, v in COLORS["rabbit"].items() if k != "white"}}
    COLORS["penguin"] = {"navy": ("원본", (46, 46, 64), (98, 94, 130), (34, 34, 48)), "deep": COLORS["penguin"]["navy"], **{k: v for k, v in COLORS["penguin"].items() if k != "navy"}}
    COLORS["squirrel"] = {"brown": ("원본", (142, 118, 108), (176, 150, 138), (98, 80, 76)), "chestnut": COLORS["squirrel"]["brown"], **{k: v for k, v in COLORS["squirrel"].items() if k != "brown"}}
    PETS["rabbit"] = PETS["rabbit"][:3] + ("달나라 여행",) + PETS["rabbit"][4:]
    PETS["penguin"] = PETS["penguin"][:3] + ("눈 언덕 미끄럼",) + PETS["penguin"][4:]
    PETS["cat"] = PETS["cat"][:3] + ("담장 산책",) + PETS["cat"][4:]
    PETS["squirrel"] = PETS["squirrel"][:3] + ("하늘다람쥐 활공",) + PETS["squirrel"][4:]
    for _pet in ("cat", "hamster"):
        COLORS[_pet]["cheese"] = ("원본",) + COLORS[_pet]["cheese"][1:]


if traced:                                     # 카피바라는 따온 그림으로만 있다
    PETS["capybara"] = ("카피바라", None, ("아기 카피바라", "귤 카피바라", "온천 카피바라", "카피바라 왕"), "거북이 타기", "귤 뿌리기")
    COLORS["capybara"] = {"brown": ("원본", (224, 143, 92), (252, 188, 146), (170, 96, 66)),
                          "choco": ("초코", (150, 104, 82), (190, 146, 120), (104, 70, 56)),
                          "gray": ("회색", (160, 162, 176), (204, 206, 216), (112, 114, 132)),
                          "cream": ("크림", (242, 214, 172), (255, 238, 208), (204, 164, 120)),
                          "pink": ("분홍", (246, 164, 184), (255, 208, 218), (206, 112, 140))}
    walk.SIDE["capybara"], walk.PACE["capybara"] = None, .42


def is_traced(pet):
    return bool(traced) and pet in traced.SPRITES


def first_color(pet):
    return next(iter(COLORS[pet]))


def tint(im, pet, color):
    """그림에 쓰인 원래 색을 고른 색으로 바꾼다."""
    if color not in COLORS[pet] or color == first_color(pet):
        return im
    old, new = COLORS[pet][first_color(pet)][1:], COLORS[pet][color][1:]
    table = dict(zip(old, new))
    if pet == "penguin":
        table.update({f: tuple(round(v + (255 - v) * .4) for v in c) for f, c in zip(FLUFF, new)})
    if pet == "rabbit":
        del table[old[1]]                      # 흰색은 눈빛과 배에도 쓰여서 그대로 둔다
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a and (r, g, b) in table:
                px[x, y] = table[r, g, b] + (a,)
    return im


def draw(pet, t=0, eye="open", stage=0, white=False, pose="", color=None):
    """완성된 한 장면. pose: ""|climb|hold|dig|rest|crouch|hug|juggle|full|walk(옆모습)|look(정면)|run(이쪽으로 뛰어오기. 네발 동물은 이것만 그림이 더 크다), white: 진화할 때의 하얀 실루엣. 발이 그림 맨 아래에 닿는다."""
    if is_traced(pet):
        return traced.draw(pet, pose if pose in ("walk", "stand", "run") or pose == "glide" and pet == "squirrel" or pose == "leap" and pet == "cat" or pose == "ride" and pet == "capybara" else "front", t, eye, white, COLORS[pet][color][1:] if color in COLORS[pet] and color != first_color(pet) else None, stage)
    if pose == "run" and pet in run.RUNNERS:
        table = dict(zip(COLORS[pet][first_color(pet)][1:], COLORS[pet].get(color, COLORS[pet][first_color(pet)])[1:]))
        return run.draw(pet, tint(PETS[pet][1](stage, 0, eye, pose), pet, color), stage, t, lambda c: table.get(c, c))
    im = walk.SIDE[pet](stage, t, eye) if pose == "walk" else look.penguin(stage, t, eye, True) if pose == "run" and pet == "penguin" else look.LOOK[pet](stage, t, eye) if pose in ("look", "run") and pet in look.LOOK else PETS[pet][1](stage, t, eye, pose)
    im = tint(im, pet, color)
    out = Image.new("RGBA", (W, H))
    out.paste(im, (0, 1))
    if white:
        flat = Image.new("RGBA", (W, H), WHT + (255,))
        flat.putalpha(out.getchannel("A"))
        return flat
    return out
