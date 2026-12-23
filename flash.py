"""작업 표시줄에서 어떤 프로그램이 깜박였는지 알아챈다. 프로그램 이름만 보고, 창 제목이나 내용은 읽지 않는다."""
import ctypes
import os
from ctypes import wintypes as w

TEAMS = "ms-teams.exe", "teams.exe"
HSHELL_FLASH = 0x8006
SAME, REST = 10, 60                # 이만큼(초) 안에 이어진 깜박임은 한 번으로 보고, 알린 뒤에는 이만큼 쉰다

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
user32, kernel32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
user32.DefWindowProcW.argtypes, user32.DefWindowProcW.restype = [w.HWND, w.UINT, w.WPARAM, w.LPARAM], LRESULT
user32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
user32.CreateWindowExW.restype = w.HWND
user32.RegisterShellHookWindow.argtypes = user32.DestroyWindow.argtypes = [w.HWND]
for _f in (user32.IsWindow, user32.IsWindowVisible, user32.IsIconic, user32.SetForegroundWindow):
    _f.argtypes = [w.HWND]
user32.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
kernel32.OpenProcess.argtypes, kernel32.OpenProcess.restype = [w.DWORD, w.BOOL, w.DWORD], w.HANDLE
kernel32.CloseHandle.argtypes = [w.HANDLE]
kernel32.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)]
kernel32.GetModuleHandleW.argtypes, kernel32.GetModuleHandleW.restype = [w.LPCWSTR], w.HMODULE


class WndClass(ctypes.Structure):
    _fields_ = [("style", w.UINT), ("proc", WNDPROC), ("cls_extra", ctypes.c_int), ("wnd_extra", ctypes.c_int), ("instance", w.HINSTANCE),
                ("icon", w.HANDLE), ("cursor", w.HANDLE), ("brush", w.HANDLE), ("menu", w.LPCWSTR), ("name", w.LPCWSTR)]


def program(hwnd):
    """창을 띄운 프로그램의 파일 이름(소문자)"""
    pid = w.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = kernel32.OpenProcess(0x1000, False, pid.value)        # 이름만 물어보는 권한
    if not handle:
        return ""
    buf, size = ctypes.create_unicode_buffer(1024), w.DWORD(1024)
    kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
    kernel32.CloseHandle(handle)
    return os.path.basename(buf.value).lower()


def open_teams(hwnd):
    """깜박였던 Teams 창을 앞으로 가져온다. 그 창이 이미 닫혔으면 Teams를 연다."""
    if hwnd and user32.IsWindow(hwnd) and user32.IsWindowVisible(hwnd) and program(hwnd) in TEAMS:
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)         # 최소화를 푼다
        user32.SetForegroundWindow(hwnd)
        return
    try:
        os.startfile("msteams:")
    except OSError:                            # Teams가 없는 PC
        pass


class FlashWatch:
    """보이지 않는 창으로 깜박임 소식을 받아 found(프로그램 이름, 창)를 부른다. 메시지는 Qt가 돌리는 루프에서 온다."""

    def __init__(self, found):
        self.found, self.message = found, user32.RegisterWindowMessageW("SHELLHOOK")
        self.proc = WNDPROC(self.receive)      # 창이 있는 동안 지워지면 안 된다
        instance, name = kernel32.GetModuleHandleW(None), f"DesktopPetFlash{id(self)}"
        user32.RegisterClassW(ctypes.byref(WndClass(proc=self.proc, instance=instance, name=name)))
        self.hwnd = user32.CreateWindowExW(0, name, "", 0, 0, 0, 0, 0, None, None, instance, None)
        self.on = bool(self.hwnd and user32.RegisterShellHookWindow(self.hwnd))

    def receive(self, hwnd, msg, wp, lp):
        if msg == self.message and wp == HSHELL_FLASH:
            self.found(program(lp), lp)
        return user32.DefWindowProcW(hwnd, msg, wp, lp)

    def stop(self):
        user32.DestroyWindow(self.hwnd)


class Teams:
    """Teams는 한 번 알릴 때 여러 번 깜박인다. 새로 알릴 때만 True"""

    def __init__(self):
        self.flash_at = self.told_at = -999

    def flashed(self, name, now):
        if name not in TEAMS:
            return False
        new = now - self.flash_at > SAME and now - self.told_at > REST
        self.flash_at = now
        if new:
            self.told_at = now
        return new
