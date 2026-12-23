"""로그인할 때 동물을 자동으로 띄운다. 현재 사용자의 Run 값 하나만 쓰므로 관리자 권한이 필요 없다.

python autostart.py on | off | status | run(등록된 명령 그대로 지금 실행)
"""
import subprocess
import sys
import winreg
from pathlib import Path

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "DesktopPet"


def command():
    """로그인할 때 실행할 명령. exe로 만든 앱이면 그 exe, 아니면 pythonw와 스크립트"""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    return f'"{Path(sys.executable).with_name("pythonw.exe")}" "{Path(__file__).resolve().with_name("pet.py")}"'


def read(name=None):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, name or NAME)[0]
    except OSError:
        return None


def turn(on):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if on:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, command())
        elif read():
            winreg.DeleteValue(key, NAME)


def main(action):
    if action in ("on", "off"):
        turn(action == "on")
    if action == "run" and read():
        subprocess.Popen(read(), cwd="C:\\")
    print("autostart:", read() or "off")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "status")
