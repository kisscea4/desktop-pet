"""로그인할 때 동물을 자동으로 띄운다. 현재 사용자의 Run 값 하나만 쓰므로 관리자 권한이 필요 없다.

python autostart.py on | off | status | run(등록된 명령 그대로 지금 실행)
"""
import subprocess
import sys
import winreg
from pathlib import Path

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "DesktopPet"


def read(name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, name)[0]
    except OSError:
        return None


def main(action):
    if action in ("on", "off"):
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if action == "on":
                pythonw = Path(sys.executable).with_name("pythonw.exe")
                script = Path(__file__).resolve().with_name("pet.py")
                winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, f'"{pythonw}" "{script}"')
            elif read(NAME):
                winreg.DeleteValue(key, NAME)
    if action == "run" and read(NAME):
        subprocess.Popen(read(NAME), cwd="C:\\")
    print("autostart:", read(NAME) or "off")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "status")
