"""따온 동물(traced.py)이 진화하면 걸치는 것. 원본 그림은 그대로 두고 위(망토의 정면은 뒤)에 얹는다. 자리는 왼쪽을 보는 원본의 칸 단위다."""
from PIL import Image, ImageChops, ImageDraw

COL = {"Y": (255, 205, 72), "G": (214, 148, 40), "R": (220, 62, 70), "r": (170, 40, 54), "k": (54, 48, 80), "n": (88, 80, 122), "b": (124, 74, 44),
       "c": (92, 52, 32), "w": (250, 246, 238), "g": (74, 150, 84), "d": (44, 104, 62), "o": (244, 140, 50), "O": (206, 104, 34), "s": (76, 70, 78), "t": (222, 170, 96), "B": (78, 146, 222), "D": (50, 104, 176), "u": (212, 214, 224)}
ART = {
    "crown": ("Y...Y...Y", "YY.YYY.YY", "YYYYYYYYY", "YYRYYYRYY", "GGGGGGGGG"),
    "tophat": ("..knkkkkk..", "..knkkkkk..", "..knkkkkk..", "..RRRRRRR..", "..rrrrrrr..", "kkkkkkkkkkk"),
    "feather": ("..........ww", ".....bbb.www", "...bbbbbbww.", "...bbbbbbw..", "...YYYYYYY..", "ccccccccccccc"),
    "robin": ("..........RR", ".....ggg.RR.", "...ggggggR..", "..gggggggg..", ".gggggggggg.", "dddddddddddd"),
    "crest": ("Y....Y...", "YY...YY..", ".YY..YYY.", ".GYY..GYY", "..GYYYGYY"),
    "bell": (".YY.", "YwYY", "YYYG", ".kk."),
    "carrot": (".g.g.", "..d..", ".ooo.", ".oOo.", ".ooo.", "..o..", "..O.."),
    "seed": ("..s..", ".sws.", ".sws.", "sswss", ".sws.", "..s.."),
    "acorn": ("...c...", ".ccbcc.", "ccbcbcc", ".tttttt"[:7], ".ttttO.", "..ttO..", "...t..."),
    "bow": ("R...R", "RRrRR", "R...R"),
    "mandarin": ("...dgg", "...dg.", ".oooo.", "owoooo", "oooooo", "oooooO", ".oOOO."),
    "towel": (".wwwwwwww.", "wwwwwwwwww", "BBBBBBBBBB", "wwwwwwwwwu", "uuuuuuuuuu"),
    "knot": ("BB..", "DBB.", ".DB.", "DBB.", "BB.."),
}
CAPE = {"cat": (150, 62, 122), "rabbit": (74, 88, 176), "hamster": (214, 60, 66), "penguin": (124, 76, 186), "squirrel": (42, 124, 98), "capybara": (52, 112, 168), "capyride": (52, 112, 168)}
HAT = {"cat": "feather", "rabbit": "tophat", "squirrel": "robin", "penguin": "crest", "capybara": "towel", "capyride": "towel"}
# 옆(0)과 정면(1): 모자 밑변의 가운데, 손이나 목의 가운데, 망토
TOP = {"cat": ((17, 7), (27, 7)), "rabbit": ((21, 12), (27, 11)), "hamster": ((20, 13), (27, 9)), "penguin": ((26, 6), (27, 6)), "squirrel": ((32, 8), (38, 8)), "capybara": ((22, 8), (27, 7)), "capyride": ((19, 11),)}      # capyride: 거북이에 탄 카피바라
HAND = {"cat": ((18, 25), (27, 23)), "rabbit": ((14, 22), (27, 28)), "hamster": ((14, 26), (27, 28)), "penguin": ((26, 25), (32, 25)), "squirrel": ((29, 23), (38, 23)), "capybara": ((20, 26), (27, 26)), "capyride": ((20, 26),)}
BACK = {"cat": ((26, 16), (41, 16), (44, 24), (30, 26), (24, 22)), "rabbit": ((28, 17), (38, 17), (43, 25), (33, 29), (26, 23)),
        "hamster": ((31, 18), (38, 17), (42, 25), (33, 28), (27, 25)), "penguin": ((27, 17), (38, 14), (43, 30), (33, 34), (28, 27)),
        "squirrel": ((40, 12), (48, 14), (53, 29), (46, 35), (41, 23)),
        "capybara": ((31, 14), (38, 14), (43, 23), (36, 29), (30, 23)), "capyride": ((27, 14), (35, 15), (42, 22), (36, 29), (27, 22))}
SIDES = {"cat": (19, 35, 21), "rabbit": (19, 35, 25), "hamster": (17, 37, 26), "penguin": (17, 37, 21), "squirrel": (29, 47, 21), "capybara": (13, 41, 17)}      # 정면 망토: 왼쪽, 오른쪽, 어깨 높이
BAND = {("hamster", 0): ((12, 16), (31, 16), (31, 17), (12, 17)), ("hamster", 1): ((14, 11), (40, 11), (40, 12), (14, 12)),
        ("cat", 0): ((26, 18), (27, 19), (18, 25), (16, 23)), ("cat", 1): ((20, 20), (34, 20), (34, 21), (20, 21)),
        ("penguin", 0): ((14, 20), (27, 20), (30, 18), (31, 20), (28, 22), (14, 22)), ("penguin", 1): ((18, 20), (36, 20), (36, 22), (18, 22))}


def put(im, pet, front, stage, q, dy, cape=True, belly=False):
    """q: 한 칸의 px 수, dy: 이 장면에서 몸이 솟은 px 수(위가 -)"""
    v, w, h = int(front), im.width // q, im.height // q
    body = im.getchannel("A").point(lambda a: 255 if a == 255 else 0)

    def layer():
        a = Image.new("RGBA", (w, h))
        return a, ImageDraw.Draw(a)

    def add(a, inside=False, under=False):
        nonlocal im
        a = ImageChops.offset(a.resize(im.size, 0), 0, dy)
        if inside:                             # 몸에 감기는 것은 몸 안쪽에만 칠한다
            a.putalpha(ImageChops.multiply(a.getchannel("A"), body))
        im = Image.alpha_composite(a, im) if under else Image.alpha_composite(im, a)

    def stamp(name, x, y):
        """가운데 x, 밑변 y"""
        a, art = layer()[0], ART[name]
        n = max(map(len, art))
        for j, row in enumerate(art):
            for i, c in enumerate(row):
                p = (round(x - n / 2) + i, y - len(art) + 1 + j)
                if c != "." and 0 <= p[0] < w and 0 <= p[1] < h:
                    a.putpixel(p, COL[c] + (255,))
        add(a)

    def band(color):
        a, d = layer()
        d.polygon(BAND[pet, v], fill=color + (255,))
        add(a, True)

    tx, ty = TOP[pet][v]
    hx, hy = HAND[pet][v]
    if stage == 1:
        if pet == "cat":
            band(COL["R"])
            stamp("bell", hx, hy + 1)
        elif pet == "penguin":
            a, d = layer()
            d.rectangle((hx - 2, hy - 3, hx + 1, hy + 3), fill=COL["r"] + (255,))
            d.rectangle((hx - 2, hy + 2, hx + 1, hy + 2), fill=COL["w"] + (255,))
            add(a)
            band(COL["R"])
        elif pet in ("capybara", "capyride"):  # 머리에 얹은 귤
            stamp("mandarin", tx, ty + 1)
        else:
            stamp({"rabbit": "carrot", "hamster": "seed", "squirrel": "acorn"}[pet], hx, hy + 3)
    elif stage == 2:
        if pet == "hamster":
            band(COL["B"])
            stamp("knot", BAND[pet, v][1][0] - (3 if front else 0), BAND[pet, v][1][1] + 3)
        else:
            stamp(HAT[pet], tx + (3 if pet == "penguin" else 0), ty)
        if pet == "rabbit" and front:
            stamp("bow", 27, 27)
        if pet == "cat":                       # 장화. 뛰는 자세(belly)는 배와 가슴의 흰 털을 빼고 발에만 신긴다
            px = im.load()
            for y in range((33 if belly and dy > 0 else 25 if belly else 31) * q, im.height):
                for x in range(im.width):
                    if belly and not (x < 19 * q or x >= 47 * q or y >= 33 * q and not 27 * q <= x < 35 * q):
                        continue
                    if px[x, y][3] == 255 and min(px[x, y][:3]) > 180:
                        px[x, y] = COL["b"] + (255,)
    elif stage == 3:
        c = CAPE[pet]
        a, d = layer()
        if front:
            x0, x1, y = SIDES[pet]
            d.polygon(((x0, y), (x1, y), (x1 + 6, h - 1), (x0 - 6, h - 1)), fill=tuple(round(u * .86) for u in c) + (255,))
            d.line((x0 - 5, h - 3, x1 + 5, h - 3), fill=COL["Y"] + (255,))
            if cape:
                add(a, under=True)
        else:
            d.polygon(BACK[pet], fill=c + (255,))
            d.line(BACK[pet][:2], fill=tuple(min(255, round(u * 1.25)) for u in c) + (255,), width=3)
            _, _, p, r, s = BACK[pet]
            d.line(((p[0], p[1] - 2), (r[0], r[1] - 2), (s[0], s[1] - 2)), fill=COL["Y"] + (255,))
            add(a, True)
        stamp("crown", tx, ty)
    return im
