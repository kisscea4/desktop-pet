"""도트 고래 그림. 외부 이미지 없이 코드로 찍는다. 오른쪽을 보는 모습이 기본."""
import math
from PIL import Image, ImageDraw

import canvas
import look

W, H = 40, 36
K = (31, 38, 77, 255)
BODY, LIGHT, SHADE = (91, 155, 230, 255), (150, 203, 250, 255), (62, 115, 192, 255)
BELLY, BELLY2 = (245, 249, 255, 255), (198, 214, 238, 255)
HORN = (255, 205, 110, 255)
PINK, WHITE = (255, 150, 170, 255), (255, 255, 255, 255)
WATER, WATER2 = (120, 200, 250, 255), (205, 238, 255, 255)


def _outline(im):
    """칠해진 모양 둘레에 어두운 한 칸 테두리를 두른다."""
    (w, h), src, out = im.size, im.load(), im.copy()
    px = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0 and any(
                    0 <= x + a < w and 0 <= y + b < h and src[x + a, y + b][3]
                    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = K
    return out


def _whale(stage=0, t=0, eye="open", spout=1.0, flip=False):
    """stage: 진화 단계 0~3. 몸과 도화지 크기는 같고 뿔·등지느러미·꼬리·무늬만 달라진다. t: 동작 프레임 번호, eye: open|closed|tired|happy, spout: 물줄기 세기 0~1, flip: 뒤집힌 배"""
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    wag = (0, 1, 2, 1)[t % 4]
    # 꼬리
    d.polygon([(5, 17 + wag), (9, 17 + wag), (15, 23), (14, 31), (8, 26)], fill=BODY)
    d.polygon([(6, 18 + wag), (1, 16 + wag), (1, 12 + wag), (4, 12 + wag), (7, 16 + wag)], fill=BODY)
    d.polygon([(6, 18 + wag), (7, 15 + wag), (10, 11 + wag), (13, 12 + wag), (12, 16 + wag)], fill=LIGHT)
    if stage >= 2:                     # 꼬리 끝이 길고 뾰족해진다
        d.polygon([(4, 17 + wag), (0, 13 + wag), (1, 8 + wag), (7, 15 + wag)], fill=BODY)
        d.polygon([(8, 15 + wag), (13, 8 + wag), (14, 13 + wag), (11, 17 + wag)], fill=LIGHT)
    # 등지느러미와 뿔: 몸통보다 먼저 그려 밑동이 몸에 가려진다
    for x, tip in ((), ((17, 13),), ((18, 12), (14, 15)), ((19, 10), (16, 13), (12, 16)))[stage]:
        d.polygon([(x - 2, 22), (x - 2, tip), (x + 3, 20)], fill=SHADE)
    if stage:
        tx, ty = ((), (33, 11), (36, 8), (37, 6))[stage]
        d.polygon([(28, 19), (tx, ty), (33, 21)], fill=HORN)
    if stage == 3:
        d.polygon([(25, 18), (29, 8), (30, 18)], fill=HORN)
    # 몸통: 그림자 → 본색 → 밝은 면
    d.ellipse((10, 16, 36, 34), fill=SHADE)
    d.ellipse((10, 16, 36, 32), fill=BODY)
    d.ellipse((17, 17, 32, 22), fill=LIGHT)
    d.ellipse((16, 19, 34, 27), fill=BODY)
    # 배
    mask = Image.new("L", (W, H))
    ImageDraw.Draw(mask).ellipse((10, 16, 36, 34), fill=255)
    belly = Image.new("RGBA", (W, H))
    b = ImageDraw.Draw(belly)
    b.ellipse((14, 28, 42, 42), fill=BELLY)
    for x in (19, 23, 27, 31):
        b.line((x, 32, x, 34), fill=BELLY2)
    im.paste(belly, (0, 0), Image.composite(mask, Image.new("L", (W, H)), belly.getchannel("A")))
    if stage:                          # 옆구리 무늬
        for x, y in ((14, 23), (19, 22), (24, 23))[:stage]:
            d.line([(x, y + 1), (x + 1, y), (x + 2, y + 1)], fill=HORN if stage == 3 else BELLY)
    im = _outline(im)
    d = ImageDraw.Draw(im)
    # 지느러미
    f = (0, 0, 1, 1)[t % 4]
    d.polygon([(17, 27), (22, 27), (19, 31 + f), (15, 31 + f)], fill=SHADE)
    d.line([(17, 27), (15, 31 + f), (19, 31 + f), (22, 27)], fill=K)
    # 얼굴
    ex, ey = 29, 22
    if eye == "open":
        d.rectangle((ex, ey, ex + 2, ey + 3), fill=K)
        d.point((ex + 1, ey), fill=WHITE)
        d.point((ex, ey + 1), fill=WHITE)
        if stage >= 2:                 # 다부진 눈썹
            d.line((ex - 2, ey - 2, ex + 2, ey - 1), fill=K)
    elif eye == "closed":
        d.line([(ex - 1, ey + 2), (ex, ey + 3), (ex + 2, ey + 3), (ex + 3, ey + 2)], fill=K)
    elif eye == "happy":
        d.line([(ex - 1, ey + 3), (ex, ey + 2), (ex + 1, ey + 1), (ex + 2, ey + 2), (ex + 3, ey + 3)], fill=K)
    else:
        d.line([(ex - 1, ey), (ex + 1, ey + 2), (ex - 1, ey + 4)], fill=K)
    d.rectangle((ex - 4, ey + 4, ex - 2, ey + 5), fill=PINK)
    d.point((ex + 2, ey + 6) if eye != "happy" else (ex + 1, ey + 6), fill=K)
    d.point((ex + 3, ey + 5), fill=K)
    if flip:
        im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        out = Image.new("RGBA", (W, H))
        out.paste(im, (0, H - 1 - im.getbbox()[3]))
        return out
    # 물줄기: 남은 한도만큼 높다
    if spout > 0:
        d = ImageDraw.Draw(im)
        top = 14 - max(2, round(spout * 10)) + (t % 2)
        d.line((23, top, 23, 14), fill=WATER)
        d.line((24, top, 24, 14), fill=WATER2)
        r = 2 + round(spout * 2)
        for i in range(1, r + 1):
            y = top - 1 + (i * i) // 4
            for x in (23 - i, 24 + i):
                d.point((x, y), fill=WATER2)
                d.point((x, y + 1), fill=WATER)
        if spout > .3:
            d.point((23 - r, top + r + 1 + t % 2), fill=WATER)
            d.point((24 + r, top + r + 1 + (t + 1) % 2), fill=WATER)
    return im



BASE = (K, BODY, LIGHT, SHADE, BELLY, BELLY2, PINK, WHITE, WATER, WATER2, HORN)
# 색 이름 → BASE와 같은 순서의 색
THEMES = {
    "blue": ("파랑", BASE),
    "pink": ("분홍", ((84, 34, 62), (244, 143, 177), (255, 194, 212), (214, 98, 142), (255, 248, 250), (246, 214, 226),
                     (255, 110, 130), (255, 255, 255), (120, 200, 250), (205, 238, 255), (255, 224, 130))),
    "purple": ("보라", ((45, 30, 84), (155, 125, 226), (198, 178, 250), (113, 84, 188), (249, 246, 255), (220, 210, 242),
                       (255, 150, 190), (255, 255, 255), (120, 200, 250), (205, 238, 255), (255, 205, 110))),
    "mint": ("민트", ((18, 66, 66), (92, 200, 178), (162, 234, 214), (52, 154, 138), (246, 255, 251), (202, 234, 224),
                     (255, 160, 160), (255, 255, 255), (120, 200, 250), (205, 238, 255), (255, 205, 110))),
    "mono": ("흑백 게임기", ((24, 40, 32), (136, 168, 112), (176, 200, 144), (72, 104, 80), (224, 240, 200), (176, 200, 144),
                          (72, 104, 80), (224, 240, 200), (136, 168, 112), (224, 240, 200), (224, 240, 200))),
}


def size(stage):
    """모든 단계가 같은 크기다."""
    return W, H


def hole(stage):
    """숨구멍 위치(그림 안의 칸)."""
    return 23.5, 14


def draw(t=0, eye="open", spout=1.0, flip=False, stage=0, theme="blue", white=False, front=False):
    """완성된 한 장면. stage: 0~3, theme: THEMES의 키, white: 진화할 때의 하얀 실루엣, front: 이쪽을 쳐다보는 정면"""
    im = look.whale(stage, t, eye, (BODY, LIGHT, SHADE, BELLY, BELLY2, HORN)) if front else _whale(stage, t, eye, spout, flip)
    table = dict(zip(BASE, (c[:3] + (255,) for c in THEMES[theme][1])))
    table[canvas.K + (255,)] = table[K]
    data = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if data[x, y][3]:
                data[x, y] = (255, 255, 255, 255) if white else table[data[x, y]]
    return im


if __name__ == "__main__":
    import sys
    k = 3
    sheet = Image.new("RGB", (70 * k * 7, 80 * k * 4), (190, 210, 214))
    for s in range(4):
        cells = [dict(theme=n) for n in THEMES] + [dict(eye="tired", spout=.15), dict(eye="closed", spout=0, flip=True)]
        for i, c in enumerate(cells):
            im = draw(stage=s, **c)
            im = im.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)
            sheet.paste(im, (i * 70 * k + 6, (s + 1) * 80 * k - im.height - 4), im)
    sheet.save(sys.argv[1])
