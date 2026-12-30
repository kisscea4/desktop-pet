# exe 만들기: bash build.sh <PyInstaller가 있는 python> <새 작업 폴더>
import os
from PyInstaller.utils.hooks import collect_submodules

HOOKS = collect_submodules("usage_monitor.hooks")
app = Analysis(["pet.py"], hiddenimports=["claude_pet"] + collect_submodules("uvicorn") + HOOKS, excludes=["tkinter", "unittest", "numpy"])
hook = Analysis(["um_hook.py"], hiddenimports=HOOKS, excludes=["tkinter", "uvicorn", "fastapi", "pydantic", "PySide6", "PIL", "sqlite3", "asyncio"])
# 이 앱이 쓰지 않는 큰 파일은 뺀다(소프트웨어 OpenGL, AVIF, Qt 번역)
skip = lambda n: os.path.basename(n).lower().startswith(("opengl32sw", "_avif")) or "translations" in n.lower()
app.binaries = [x for x in app.binaries if not skip(x[0])]
app.datas = [x for x in app.datas if not skip(x[0])]
exe = EXE(PYZ(app.pure), app.scripts, exclude_binaries=True, name="desktop-pet", console=False, upx=False, icon="docs/icon.ico")
hook_exe = EXE(PYZ(hook.pure), hook.scripts, exclude_binaries=True, name="um-hook", console=True, upx=False)
COLLECT(exe, hook_exe, app.binaries, app.datas, hook.binaries, hook.datas, name="desktop-pet", upx=False)
