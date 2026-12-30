#!/bin/bash
# exe와 배포용 ZIP 만들기.  bash build.sh <PyInstaller·fastapi·uvicorn이 있는 python> <새 작업 폴더>
set -e
E=$(cd "$(dirname "$0")" && pwd); PY=$(realpath "$1"); mkdir "$2"; cd "$2"; W=$PWD
(cd "$E" && git ls-files -z -co --exclude-standard | xargs -0 cp --parents -t "$W")
"$PY" -m PyInstaller desktop-pet.spec --noconfirm --log-level WARN
# 안내문, 라이선스, 함께 넣은 usage_monitor의 소스
D=dist/desktop-pet; mkdir -p $D/source $D/licenses
cp LICENSE START.txt THIRD-PARTY.md $D/; cp panel.py state.py monitor.py claude_pet.py um_hook.py $D/source/
cp -r usage_monitor $D/source/; find $D/source -name __pycache__ -prune -exec rm -r {} +
cp licenses/* $D/licenses/
"$PY" - $D/licenses <<'P'
import shutil, sys
from importlib.metadata import distributions
for d in distributions():
    if (d.name or "").lower() in ("pip", "setuptools", "pyinstaller", "pyinstaller-hooks-contrib", "altgraph", "pefile", "pywin32-ctypes", "packaging"): continue
    for f in d.files or []:
        if "dist-info" in str(f) and any(w in f.name.upper() for w in ("LICENSE", "COPYING", "NOTICE")) and "Commercial" not in f.name:
            shutil.copy(d.locate_file(f), f"{sys.argv[1]}/{d.name}-{f.name}")
P
"$PY" -c "import shutil; shutil.make_archive('desktop-pet-windows', 'zip', 'dist', 'desktop-pet')"
