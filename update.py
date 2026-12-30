"""새 버전 확인과 바꾸기. GitHub Releases의 최신 ZIP을 쓴다. 바꾸는 것은 사용자가 메뉴를 눌렀을 때만 한다.

순서: ZIP을 받아 GitHub가 알려 준 SHA-256과 견준다 → update 폴더에 푼다 → 그 안의 새 exe(도우미)를 켜고 이 앱은 꺼진다
→ 도우미가 옛 파일을 옆으로 옮기고 새 파일을 넣은 뒤 앱을 다시 켠다. 하나라도 실패하면 옛 파일을 되돌린다. settings.json은 건드리지 않는다.
"""
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

VERSION = "1.7.3"
REPO = "kisscea4/desktop-pet"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
PAGE = f"https://github.com/{REPO}/releases/latest"
FILES = f"https://github.com/{REPO}/releases/download/"
EXE = "desktop-pet.exe"
SIZE_MAX = 300_000_000


def number(tag):
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", tag or "")
    return tuple(map(int, m.groups())) if m else (0, 0, 0)


def _open(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "desktop-pet"}), timeout=20)


def check():
    """새 버전이 있으면 {version, url, sha}, 없으면 None. 확인하지 못하면 OSError·ValueError"""
    with _open(API) as r:
        data = json.loads(r.read(1_000_000))
    if number(data["tag_name"]) <= number(VERSION):
        return None
    for a in data["assets"]:
        sha = re.fullmatch(r"sha256:([0-9a-f]{64})", a.get("digest") or "")
        if a["name"] == "desktop-pet-windows.zip" and a["browser_download_url"].startswith(FILES) and sha:
            return {"version": data["tag_name"].lstrip("v"), "url": a["browser_download_url"], "sha": sha[1]}
    raise ValueError("받을 파일이 없음")


def fetch(new, home, progress=lambda pct: None):
    """home/update에 받아서 푼다. 도우미로 켤 exe의 경로를 돌려준다."""
    work = Path(home) / "update"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    zip_path, sha, done = work / "new.zip", hashlib.sha256(), 0
    with _open(new["url"]) as r, open(zip_path, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        while part := r.read(1 << 18):
            done += len(part)
            if done > SIZE_MAX:
                raise ValueError("파일이 너무 큼")
            sha.update(part)
            f.write(part)
            progress(done * 100 // total if total else 0)
    if sha.hexdigest() != new["sha"]:
        raise ValueError("받은 파일이 원본과 다름")
    with zipfile.ZipFile(zip_path) as z:
        if any(not n.startswith("desktop-pet/") or ".." in n.split("/") or ":" in n or "\\" in n for n in z.namelist()) or f"desktop-pet/{EXE}" not in z.namelist():
            raise ValueError("ZIP의 모양이 다름")
        z.extractall(work / "new")
        z.extractall(work / "run")             # 도우미가 켜져 있는 동안에는 자기 파일을 옮길 수 없어서 하나 더 푼다
    return work / "run" / "desktop-pet" / EXE


def launch(args):
    """다른 exe(또는 자신)를 켠다. PyInstaller가 물려주는 환경은 비운다."""
    subprocess.Popen([str(a) for a in args], cwd=os.environ.get("SystemRoot", "C:\\"), env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}, close_fds=True)


def _move(a, b, tries=60):
    """백신이나 hook이 잠깐 쥐고 있을 수 있어서 30초까지 다시 해 본다."""
    for i in range(tries):
        try:
            return os.rename(a, b)
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(.5)


def swap(home, tries=60):
    """home/update/new의 파일로 바꾼다. 실패하면 되돌리고 False"""
    home = Path(home)
    new, old, moved = home / "update" / "new" / "desktop-pet", home / "update" / "old", []
    try:
        old.mkdir()
        for item in sorted(new.iterdir()):
            if (home / item.name).exists():
                _move(home / item.name, old / item.name, tries)
                moved.append((old / item.name, home / item.name))
            _move(item, home / item.name, tries)
            moved.append((home / item.name, item))
        return True
    except OSError:
        for a, b in reversed(moved):
            _move(a, b, tries)
        return False


def finish(pid, home):
    """도우미가 하는 일: 옛 앱이 꺼지기를 기다렸다가 바꾸고 다시 켠다."""
    k = ctypes.WinDLL("kernel32")
    k.OpenProcess.restype = ctypes.c_void_p
    k.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    h = k.OpenProcess(0x00100000, False, pid)            # SYNCHRONIZE
    if h:
        k.WaitForSingleObject(h, 60_000)
    ok = swap(home)
    launch([Path(home) / EXE, "--updated", "ok" if ok else "fail"])


def clean(home):
    """바꾼 뒤 남은 폴더를 지운다. 도우미가 꺼질 때까지 몇 번 해 본다."""
    work = Path(home) / "update"
    for _ in range(20):
        if not work.exists():
            return
        shutil.rmtree(work, ignore_errors=True)
        time.sleep(1)


class Updater(QObject):
    """메뉴의 업데이트 항목. 하루에 한 번 새 버전이 있는지만 본다."""
    done = Signal(object)

    def __init__(self, pet, home, frozen):
        super().__init__(pet)
        self.pet, self.home, self.frozen = pet, home, frozen
        self.new, self.busy, self.pct, self.asked = None, False, None, False
        self.done.connect(self.finished)
        self.timer = QTimer(self, interval=24 * 3600 * 1000, timeout=lambda: self.look(False))
        self.timer.start()
        QTimer.singleShot(60_000, self, lambda: self.look(False))

    def menu(self, m):
        if self.pct is not None:
            m.addAction(f"업데이트 받는 중… {self.pct}%").setEnabled(False)
        elif self.new:
            m.addAction(f"업데이트 (새 버전 {self.new['version']} 있어요)", self.start)
        else:
            m.addAction(f"업데이트 (지금 {VERSION})", lambda: self.look(True)).setEnabled(not self.busy)

    def work(self, job):
        self.busy = True

        def run():
            try:
                out = job()
            except Exception as e:             # 인터넷, 디스크, 백신 등 무엇이든 앱은 계속 돌아야 한다
                out = e
            try:
                self.done.emit(out)
            except RuntimeError:
                pass                           # 그사이 앱이 꺼졌다
        threading.Thread(target=run, daemon=True).start()

    def look(self, asked):
        if not self.busy:
            self.asked = asked
            self.work(check)

    def start(self):
        if not self.frozen:                    # Python으로 설치했으면 받는 곳만 연다
            os.startfile(PAGE)
        elif not self.busy:
            self.pct = 0
            self.pet.tell(f"새 버전 {self.new['version']}을 받고 있어요. 다 받으면 다시 켜져요")
            self.work(lambda: fetch(self.new, self.home, lambda p: setattr(self, "pct", p)))

    def finished(self, out):
        fetching, self.busy, self.pct = self.pct is not None, False, None
        if isinstance(out, Path):
            try:
                launch([out, "--finish", os.getpid(), "--home", self.home])
            except OSError:
                self.pet.tell("업데이트하지 못했어요. 쓰던 버전 그대로예요")
                return
            self.pet.leave_app()
        elif isinstance(out, Exception):
            if fetching:
                self.pet.tell("업데이트하지 못했어요. 쓰던 버전 그대로예요")
            elif self.asked:
                self.pet.tell("새 버전을 확인하지 못했어요. 나중에 다시 해 주세요")
        else:
            self.new = out
            if self.asked and out:             # 메뉴를 눌렀으면 더 묻지 않고 바로 바꾼다
                self.start()
            elif self.asked:
                self.pet.tell("지금이 가장 새 버전이에요")
