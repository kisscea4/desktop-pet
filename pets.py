"""고래 말고 다른 동물들의 도트 그림. 모두 고래와 같은 크기(40x36칸)이고 오른쪽을 본다. stage: 0~3"""
from PIL import Image, ImageChops, ImageDraw

W, H = 40, 36
K = (34, 32, 52)
WHT, PINK, GOLD, GOLD2, RED = (255, 255, 255), (255, 140, 150), (255, 203, 70), (224, 150, 40), (222, 70, 76)
BR, BR2, FACE = (150, 92, 56), (186, 124, 80), (252, 214, 168)


class C:
    """겹쳐 그릴 때마다 한 칸짜리 외곽선이 생기는 도트 캔버스. clip은 앞서 그린 모양 안에만 칠할 때 쓴다."""

    def __init__(self, w=W, h=H):
        self.im = Image.new("RGBA", (w, h))

    def part(self, fn, col, line=True, clip=None):
        m = Image.new("L", self.im.size)
        fn(ImageDraw.Draw(m))
        if clip:
            m = ImageChops.multiply(m, clip)
        if line:
            for at in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                self.im.paste(K + (255,), at, m)
        self.im.paste(col + (255,), (0, 0), m)
        return m

    def e(self, box, col, line=True, clip=None):
        return self.part(lambda d: d.ellipse(box, fill=255), col, line, clip)

    def r(self, box, col, line=False, clip=None):
        return self.part(lambda d: d.rectangle(box, fill=255), col, line, clip)

    def p(self, pts, col, line=True, clip=None):
        return self.part(lambda d: d.polygon(pts, fill=255, outline=255), col, line, clip)

    def l(self, pts, col, w=1, line=False, clip=None):
        return self.part(lambda d: d.line(pts, fill=255, width=w), col, line, clip)

    def eye(self, x, y, mode="open"):
        if mode == "closed":
            self.l([(x - 1, y + 2), (x + 2, y + 2)], K)
        elif mode == "happy":
            self.l([(x - 1, y + 2), (x, y + 1), (x + 1, y + 1), (x + 2, y + 2)], K)
        else:
            self.r((x, y, x + 2, y + 3), K)
            self.r((x + 1, y, x + 1, y + 1), WHT)
            if mode == "tired":
                self.r((x - 1, y, x + 3, y + 1), K)


def crown(c,x,y,w=10):
    c.p([(x,y),(x,y-4),(x+w//4,y-2),(x+w//2,y-6),(x+w-w//4,y-2),(x+w,y-4),(x+w,y)],GOLD); c.r((x,y,x+w,y),GOLD2); c.r((x+w//2,y-1,x+w//2,y-1),RED)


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
        if pose != "climb": c.l([(35,8),(35,33)],RED,2,True); c.r((34,8,36,10),GOLD); c.r((34,31,36,33),GOLD)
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


# 이름, 그리기, 단계 이름, 재주 이름, 다 했을 때 뿌리는 것
PETS = {
    "whale": ("고래", None, ("아기 고래", "뿔 고래", "대왕 고래", "전설 고래"), "파도 타고 점프", "물 뿜기"),
    "bee": ("벌", bee, ("아기 벌", "일벌", "기사 벌", "여왕벌"), "8자 비행", "꿀 뿌리기"),
    "hamster": ("햄스터", hamster, ("아기 햄스터", "씨앗 부자", "모험가 햄스터", "햄스터 왕"), "쳇바퀴 굴리기", "씨앗 뿌리기"),
    "penguin": ("펭귄", penguin, ("솜털 펭귄", "목도리 펭귄", "황금 깃 펭귄", "황제 펭귄"), "배로 미끄러지기", "물고기 뿌리기"),
    "monkey": ("원숭이", monkey, ("아기 원숭이", "바나나 원숭이", "무술 원숭이", "원숭이 왕"), "나무 타기", "바나나 뿌리기"),
    "rabbit": ("토끼", rabbit, ("아기 토끼", "당근 토끼", "마술사 토끼", "달토끼 왕"), "당근 뽑기", "당근 뿌리기"),
}


def draw(pet, t=0, eye="open", stage=0, white=False, pose=""):
    """완성된 한 장면. pose: ""|climb|hold|dig|rest, white: 진화할 때의 하얀 실루엣. 발이 그림 맨 아래에 닿는다."""
    im = PETS[pet][1](stage, t, eye, pose)
    out = Image.new("RGBA", (W, H))
    out.paste(im, (0, 1))
    if white:
        flat = Image.new("RGBA", (W, H), WHT + (255,))
        flat.putalpha(out.getchannel("A"))
        return flat
    return out
