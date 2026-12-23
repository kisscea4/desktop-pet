"""도트 그림을 그리는 도구와 함께 쓰는 색."""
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


def big_eye(c, x, y):
    """동글동글하고 반짝이는 눈(4x5칸)"""
    c.r((x, y + 1, x + 3, y + 3), K)
    c.r((x + 1, y, x + 2, y + 4), K)
    c.r((x + 1, y + 1, x + 1, y + 2), WHT)
    c.r((x + 2, y + 3, x + 2, y + 3), (214, 146, 40))


def crown(c,x,y,w=10):
    c.p([(x,y),(x,y-4),(x+w//4,y-2),(x+w//2,y-6),(x+w-w//4,y-2),(x+w,y-4),(x+w,y)],GOLD); c.r((x,y,x+w,y),GOLD2); c.r((x+w//2,y-1,x+w//2,y-1),RED)
