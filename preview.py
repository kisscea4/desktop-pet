"""동물 그림을 한 장으로 모아 본다: python preview.py 나올파일.png [단계별 칸 크기]"""
import sys

from PIL import Image

import pets
import sprite

if __name__ == "__main__":
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    sheet = Image.new("RGB", (56 * k * 4, 40 * k * len(pets.PETS)), (224, 238, 246))
    for r, name in enumerate(pets.PETS):
        for s in range(4):
            im = sprite.draw(stage=s) if name == "whale" else pets.draw(name, stage=s)
            im = pets.traced.scaled(im, name, "front", k) if pets.is_traced(name) else im.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)
            sheet.paste(im, ((s * 56 + 28) * k - im.width // 2, (r * 40 + 2) * k), im)
    sheet.save(sys.argv[1])
