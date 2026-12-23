# exe 만들기: python -m pip install -r requirements.txt pyinstaller  →  python -m PyInstaller desktop-pet.spec
import os

a = Analysis(["pet.py"], excludes=["tkinter", "unittest", "numpy"])
# 이 앱이 쓰지 않는 큰 파일은 뺀다(소프트웨어 OpenGL, AVIF, Qt 번역)
skip = lambda n: os.path.basename(n).lower().startswith(("opengl32sw", "_avif")) or "translations" in n.lower()
a.binaries = [x for x in a.binaries if not skip(x[0])]
a.datas = [x for x in a.datas if not skip(x[0])]
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="desktop-pet", console=False, upx=False, icon="docs/icon.ico")
COLLECT(exe, a.binaries, a.datas, name="desktop-pet", upx=False)
