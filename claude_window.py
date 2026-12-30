"""최소화된 Claude 앱 창을 다시 올린다."""
import ctypes
from ctypes import wintypes

SW_RESTORE = 9
u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
u.IsWindowVisible.argtypes = u.IsIconic.argtypes = u.SetForegroundWindow.argtypes = [wintypes.HWND]
u.GetWindowTextLengthW.argtypes = [wintypes.HWND]
u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
k.OpenProcess.restype = wintypes.HANDLE
k.CloseHandle.argtypes = [wintypes.HANDLE]
k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def _exe(hwnd):
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = k.OpenProcess(0x1000, False, pid.value)          # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
    done = k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n))
    k.CloseHandle(h)
    return buf.value.lower().rsplit("\\", 1)[-1] if done else ""


def restore(exe="claude.exe"):
    """그 프로그램의 창이 모두 최소화되어 있으면 가장 최근 것을 올린다. 올렸으면 True"""
    found = []

    def visit(hwnd, _):
        if u.IsWindowVisible(hwnd) and u.GetWindowTextLengthW(hwnd) and _exe(hwnd) == exe:
            found.append(hwnd)
        return True
    u.EnumWindows(PROC(visit), 0)
    if not found or not all(u.IsIconic(h) for h in found):
        return False
    u.ShowWindow(found[0], SW_RESTORE)
    u.SetForegroundWindow(found[0])
    return True
