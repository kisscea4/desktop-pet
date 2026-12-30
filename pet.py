"""작업 표시줄 위에 사는 도트 동물. 고래, 벌, 햄스터, 펭귄, 원숭이, 토끼, 고양이, 다람쥐, 카피바라 가운데 고른다.

실행: pythonw pet.py   (미리 보기: --demo work|sleep [--pet bee] [--stage 0~3])
클릭: 쓰다듬기 / 더블클릭: 재주 / 끌기: 옮기기 / 오른쪽 클릭: 메뉴
"""
import argparse
import ctypes
import json
import math
import random
import sys
import threading
import time
from ctypes import wintypes
from datetime import datetime, timedelta
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)          # exe로 만든 앱인가
HERE = Path(sys.executable if FROZEN else __file__).resolve().parent
sys.path.insert(0, str(HERE / "lib"))         # 옆에 lib 폴더가 있으면 그 안의 PySide6·Pillow를 쓴다

from PySide6.QtCore import QLockFile, QPoint, QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QActionGroup, QColor, QCursor, QFont, QFontMetrics, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QWidget

import autostart
import effects
import pets
import props
import run
import sprite
import update
import walk
from notes import Post, Said
from dialogs import DayDialog, NoteDialog, confirm, inform
from flash import TEAMS, FlashWatch, Teams, open_teams
from relay import Folder, Web
from reminders import REST_MIN, TIMERS, Reminders

SETTINGS = HERE / "settings.json"
WIN_W, WIN_H = 500, 420              # 동물을 가운데 두고 위아래로 말풍선 자리를 둔 투명 창
EVOLVE_SEC = 3
LEAP_CELLS, GROUND = 36, .11          # 껑충 뛰는 토끼: 한 번에 가는 칸, 그중 바닥에 있는 몫
JUMP_EVERY = (40, 100)               # 돌아다니는 동안 자동 재주 사이의 간격(초)
LOOK_EVERY, LOOK_FOR = (5, 12), (2.2, 4)       # 걷다가 멈춰서 쳐다보기까지의 간격과 쳐다보는 시간(초)
TURN_SEC = .22                       # 돌아설 때 정면을 보이는 시간
CLICK_WAIT_MS = 230
FALL_GRAVITY, SPLASH_SEC = 1500, 1.4   # 공중에 놓았을 때 떨어지는 가속도(px/초²), 착지 물방울이 보이는 시간
AWAKE_SEC = 600                      # 깨우면 할 일이 없어도 이만큼 돌아다닌다
REMOTE = ("horizon-", "vmware-", "vmware.", "vmplayer", "vmconnect", "virtualbox", "mstsc", "msrdc", "windows365", "wfica32", "cdviewer")      # 가상머신·원격 프로그램
ASLEEP = ("sleep", "offline", "full")
SCALES = ((1, "아주 작게"), (1.25, "작게"), (1.5, "조금 작게"), (2, "보통"), (3, "크게"))
EYE = {"work": "open", "ask": "open", "done": "happy", "error": "tired", "full": "closed",
       "sleep": "closed", "offline": "closed"}
GROW_MIN = (30, 180, 600)            # 함께 지낸 시간(분)이 이만큼 되면 다음 단계로 진화
AWAKE_FOR, NAP_FOR = (240, 480), (60, 150)     # 스스로 깨어 있는 시간과 낮잠 시간(초)
PAT_SEC = 2.2
TEAMS_TEXT, TEAMS_SEC = "Teams에서 알림이 왔어요!", 10      # 누를 시간을 주려고 다른 알림보다 오래 띄운다
ALERT_SEC = 8                        # 정각 같은 알림이 떠 있는 시간. 타이머와 메모는 누를 때까지 남는다
PLAY_SEC, SAY_SEC = 180, 3           # 마우스를 따라다니는 시간, 한마디가 보이는 시간
POUNCE_SEC, POUNCE_EVERY = .5, (1.2, 3)        # 마우스 옆에서 폴짝 뛰는 시간과 그 간격
FLYING = ("whale", "bee")            # 마우스를 공중까지 따라간다. 나머지는 작업 표시줄 위에서 따라간다
PEEK_TILT = 24                       # 빼꼼할 때 앞모습을 화면 안쪽으로 기울이는 각도
PEEK = {"hide": -.06, "peek": .58, "lean": .82, "full": 1.08}      # 화면 끝에서 몸 너비의 얼마만큼 나오는가
HIDE_EVERY, HIDE_FOR, BOO_SEC = (25, 70), (.8, 1.8), 2.4      # 빼꼼하다가 쏙 숨는 간격과 시간, 더블클릭하면 다 나와 있는 시간
HELLO = ("기분 좋아요!", "오늘도 힘내요!", "같이 놀아요!", "잠깐 쉬어 가요")


def idle_sec():
    """키보드와 마우스를 마지막으로 쓴 뒤 지난 시간(초)"""
    class Info(ctypes.Structure):
        _fields_ = [("size", wintypes.UINT), ("tick", wintypes.DWORD)]
    info = Info(size=ctypes.sizeof(Info))
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return 0
    return ((ctypes.windll.kernel32.GetTickCount() - info.tick) & 0xFFFFFFFF) / 1000


def wrap(text, n=18):
    """말풍선 폭에 맞게 줄을 나눈다. 되도록 띄어쓰기에서 나눈다."""
    if "\n" in text:
        return [x for line in text.split("\n") for x in wrap(line, n)]
    lines = [""]
    for word in text.split():
        while len(word) > n:
            if lines[-1]:
                lines.append("")
            lines[-1], word = word[:n], word[n:]
        if lines[-1] and len(lines[-1]) + 1 + len(word) > n:
            lines.append("")
        lines[-1] = f"{lines[-1]} {word}".strip()
    return [x for x in lines if x]


def read_settings(path):
    try:
        return json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def program(hwnd):
    """그 창을 띄운 프로그램 파일 이름(소문자). 알 수 없으면 빈 문자열"""
    k, pid = ctypes.WinDLL("kernel32"), wintypes.DWORD()
    k.OpenProcess.restype = ctypes.c_void_p
    ctypes.windll.user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
    handle = ctypes.c_void_p(k.OpenProcess(0x1000, False, pid.value))
    if not handle:
        return ""
    path, size = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
    done = k.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size))
    k.CloseHandle(handle)
    return path.value.rsplit("\\", 1)[-1].lower() if done else ""


def remote_app():
    """가상머신이나 원격 데스크톱에서 일하는 중인가. 전체 화면이어도 발표가 아니므로 숨지 않는다."""
    hwnd = ctypes.windll.user32.GetForegroundWindow()
    return bool(hwnd) and program(hwnd).startswith(REMOTE)


def fullscreen_app(own):
    """own 창과 같은 모니터에서 앞에 있는 프로그램이 전체 화면(발표·영상)인가."""
    class Info(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("monitor", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = u.MonitorFromWindow.restype = ctypes.c_void_p
    hwnd = ctypes.c_void_p(u.GetForegroundWindow())
    if not hwnd:
        return False
    name = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(hwnd, name, 64)
    if name.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
        return False
    if u.MonitorFromWindow(hwnd, 2) != u.MonitorFromWindow(ctypes.c_void_p(own), 2):
        return False
    r, info = wintypes.RECT(), Info(size=ctypes.sizeof(Info))
    u.GetWindowRect(hwnd, ctypes.byref(r))
    u.GetMonitorInfoW(ctypes.c_void_p(u.MonitorFromWindow(hwnd, 2)), ctypes.byref(info))
    m = info.monitor
    return r.left <= m.left and r.top <= m.top and r.right >= m.right and r.bottom >= m.bottom and not u.IsZoomed(hwnd)


class Pet(QWidget):
    """혼자서도 잘 노는 동물. 다른 정보로 움직이게 하려면 이어받아 think, auto_stage, clicked 등을 바꾼다."""
    AUTO_STAGE = "자동 (함께 지낸 30분·3시간·10시간에 진화)"

    def __init__(self, demo=None, settings=None, relay=None):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Tool | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("Desktop Pet")
        self.setFixedSize(WIN_W, WIN_H)
        self.demo, self.settings_file = demo, settings or SETTINGS
        self.settings = read_settings(self.settings_file)
        self.scale = self.settings.get("scale", 2)
        self.theme = self.settings.get("theme", "blue")
        if self.theme not in sprite.THEMES:
            self.theme = "blue"
        self.pet = self.settings.get("pet", "whale")
        if self.pet not in pets.PETS:
            self.pet = "whale"
        self.colors = dict(self.settings.get("colors") or {})       # 고래 말고 다른 동물들의 색 {동물: 색}
        self.minutes = self.settings.get("minutes", 0)     # 함께 지낸 시간
        self.fixed_stage = self.settings.get("stage")      # None이면 자동으로 진화
        self.stage, self.old_stage, self.evolve_at, self.known = self.fixed_stage or 0, 0, -99, False
        self.roam = self.settings.get("roam", "taskbar")
        area = QApplication.primaryScreen().availableGeometry()
        w, h = self.size_px()                  # x, y는 그림의 왼쪽 위(모든 모니터를 잇는 좌표)
        self.x, self.y0 = area.left() + area.width() * .6, area.bottom() + 1 - h
        self.target = None
        self.anchor = self.read_anchor()       # 머무는 곳 (pin|left|right, 가운데 x, 발 y). 돌아다니면 None
        if self.anchor:
            self.x, self.y0 = self.home()
        self.slept = bool(self.settings.get("slept"))      # 재우기: 깨울 때까지 잔다
        self.out, self.boo_at, self.reaches = 0, -99, {}   # 화면 끝에서 나온 정도, 깜짝 나온 시각
        self.hide_at, self.hide_end = time.monotonic() + random.uniform(*HIDE_EVERY), -99
        self.waves = self.settings.get("waves", True)
        self.fountain_at = self.jump_at = self.pat_at = self.moved_at = -99
        self.next_jump = time.monotonic() + random.uniform(15, 40)
        self.look_at, self.look_end, self.next_look = -99, -99, time.monotonic() + random.uniform(*LOOK_EVERY)
        self.trick_from = -99, 0               # 담장 산책을 시작한 시각과 자리
        self.walked = 0                        # 옆모습으로 걸은 거리(칸). 발걸음 장면을 정한다
        self.gait, self.turn_at = 0, -99       # 걷는 힘 0~1(서서히 출발하고 멈춘다), 돌아선 시각
        self.come_at = self.pounce_at = self.say_at = -99      # 멀리서 뛰어오기 시작한 시각, 폴짝 뛴 시각, 말을 꺼낸 시각
        self.play_until, self.next_pounce, self.chasing, self.say = None, 0, False, ""
        self.napping, self.nap_at = False, time.monotonic() + random.uniform(*AWAKE_FOR)
        self.dir, self.last = -1, time.monotonic()
        self.hidden_until = 0
        self.press = None
        self.awake_until = -99
        self.fall, self.land_at = None, -99    # 떨어지는 속도(px/초). 떨어지는 중이 아니면 None
        self.dragging = False
        self.action, self.item, self.bubble_rect = "sleep", None, QRect()
        self.hello = HELLO[0]
        self.reminders = Reminders(self.settings.get("alerts"))
        self.alerts, self.alert_at, self.dialog = [], None, None      # 알릴 것들, 맨 앞 것이 뜬 시각, 열려 있는 입력 창
        self.teams, self.teams_window = Teams(), None      # 마지막으로 깜박인 Teams 창
        self.flash = FlashWatch(self.flashed) if demo is None else None
        self.cache = {}
        # 더블클릭(재주)과 구분하려고 한 번 클릭은 잠깐 기다렸다가 반응한다
        self.click = QTimer(self, interval=CLICK_WAIT_MS, singleShot=True, timeout=self.clicked)
        self.teams_click = QTimer(self, interval=QApplication.doubleClickInterval() + 50, singleShot=True,
                                  timeout=lambda: self.teams_shown() and self.dismiss())
        self.timer = QTimer(self, interval=40, timeout=self.tick)
        self.timer.start()
        self.guard = QTimer(self, interval=1000, timeout=self.every_second)
        self.guard.start()
        self.away = self.hosting = False       # 쪽지를 배달하러 나갔는가, 쪽지를 물고 온 손님이 옆에 있는가
        self.post = Post(self, relay) if relay else None
        self.updater = None                    # main이 넣는다

    # ── 이어받아 바꾸는 곳 ──
    def think(self, wall):
        """(행동, 관련 항목). 한참 놀다가 가끔 낮잠을 잔다."""
        now = time.monotonic()
        if now > self.nap_at:
            self.napping = not self.napping
            self.nap_at = now + random.uniform(*(NAP_FOR if self.napping else AWAKE_FOR))
        return "sleep" if self.napping else "work", None

    def auto_stage(self):
        return sum(self.minutes >= m for m in GROW_MIN)

    def pace(self):
        """초당 이동 거리(px)"""
        return 50

    def work_rate(self):
        return 7

    def breath(self):
        """고래 물줄기 크기 0~1"""
        return .8

    def busy(self):
        """창을 열어 두는 등 가만히 있어야 하는가."""
        return False

    def close_popup(self):
        pass

    def on_tick(self, now, wall):
        pass

    def auto_trick(self, now):
        """가끔 스스로 재주를 부리거나 좋아하는 것을 뿌린다."""
        if random.random() < .25:
            self.fountain_at = now
        else:
            self.perform(now)

    def perform(self, now):
        """재주를 부리거나, 가끔 멀리서 뛰어온다."""
        if random.random() < .4:
            self.come_at = now
        else:
            self.jump_at = now

    def clicked(self):
        """쓰다듬기"""
        self.pat_at, self.hello = time.monotonic(), random.choice(HELLO)

    def click_bubble(self, pos):
        """말풍선을 눌렀을 때 할 일이 있으면 하고 True"""
        return False

    def bubble_text(self):
        return [self.hello] if time.monotonic() - self.pat_at < PAT_SEC else []

    def evolve_note(self):
        return []

    def menu_top(self, m):
        m.addAction("쓰다듬기 (클릭)", self.clicked)

    def paint_more(self, p, left, top, w, h, occupied):
        pass

    @property
    def color(self):
        """지금 동물의 색 이름"""
        if self.pet == "whale":
            return self.theme
        c = self.colors.get(self.pet)
        return c if c in pets.COLORS[self.pet] else pets.first_color(self.pet)

    @color.setter
    def color(self, value):
        if self.pet == "whale":
            self.theme = value
        else:
            self.colors[self.pet] = value

    def body_rgb(self):
        """몸 색 (r, g, b)"""
        return sprite.THEMES[self.theme][1][1][:3] if self.pet == "whale" else pets.COLORS[self.pet][self.color][1]

    # ── 자리 ──
    def stage_names(self):
        return [f"{i + 1}단계 {n}" for i, n in enumerate(pets.PETS[self.pet][2])]

    def trick_sec(self):
        return props.TRICK_SEC[self.pet]

    def screen(self):
        """고래 가운데가 있는(없으면 가장 가까운) 모니터의 작업 영역."""
        w, h = self.size_px()
        cx, cy = self.x + w / 2, self.y0 + h / 2
        if self.peeking():                     # 몸이 화면 밖에 있어도 놓았던 모니터를 쓴다
            cx, cy = self.anchor[1], self.anchor[2] - h / 2
        areas = [s.availableGeometry() for s in QApplication.screens()]
        return min(areas, key=lambda a: max(a.left() - cx, cx - a.right(), 0) + max(a.top() - cy, cy - a.bottom(), 0))

    # ── 머무르기 ──
    def read_anchor(self):
        a = self.settings.get("anchor")
        good = isinstance(a, list) and len(a) == 3 and a[0] in ("pin", "left", "right") and all(isinstance(v, (int, float)) for v in a[1:])
        return tuple(a) if good else None

    def peeking(self):
        return self.anchor is not None and self.anchor[0] != "pin"

    def pin(self):
        """지금 자리에 고정한다."""
        w, h = self.size_px()
        if self.peeking():
            self.x = self.inside(self.x)
        self.anchor = "pin", self.x + w / 2, self.y0 + h
        self.settle()

    def peek_from(self, side):
        """화면 끝(left|right)에 숨어 얼굴만 내민다."""
        area, (_, h) = self.screen(), self.size_px()
        foot = max(area.top() + h, min(area.bottom() + 1, self.y0 + h))
        self.anchor = side, area.left() if side == "left" else area.right(), foot
        self.out, self.boo_at, self.hide_end = PEEK["hide"], -99, time.monotonic() + .5
        self.settle()

    def settle(self):
        self.fall, self.target, self.play_until = None, None, None
        self.jump_at = self.come_at = self.look_end = self.moved_at = -99
        self.gait = 0
        self.save()

    def inside(self, x):
        area = self.screen()
        return max(area.left(), min(area.right() + 1 - self.size_px()[0], x))

    def release(self):
        """다시 돌아다닌다. 공중에 있었으면 작업 표시줄로 떨어진다."""
        if self.anchor is None:
            return
        self.x = self.inside(self.x)
        self.anchor, self.target, self.jump_at = None, None, -99
        if self.roam != "all" and self.y0 < self.floor(self.screen()):
            self.fall = 0
        self.save()

    def near_side(self):
        area = self.screen()
        return "left" if self.x + self.size_px()[0] / 2 < area.center().x() else "right"

    def reach(self):
        """기울인 앞모습에서 가운데부터 화면 안쪽 끝까지와 몸 너비(칸)"""
        key = self.pet, self.stage, self.color
        if key not in self.reaches:
            if self.pet == "whale":
                im = sprite.draw(0, "open", 0, False, self.stage, self.theme, False, True)
            else:
                im = pets.draw(self.pet, 0, "open", self.stage, False, self.front_pose(), self.color)
                if pets.is_traced(self.pet):   # 어떤 그림은 한 칸이 여러 점이라 한 점으로 맞춰서 잰다
                    im = pets.traced.scaled(im, self.pet, self.front_pose(), 1)
            im = im.rotate(-PEEK_TILT, expand=True)
            box = im.getbbox()
            self.reaches[key] = box[2] - im.width / 2, min(44, box[2] - box[0])      # 긴 꼬리는 셈에 넣지 않는다
        return self.reaches[key]

    def front_pose(self):
        return "front" if pets.is_traced(self.pet) else "look"

    def greeting(self, now):
        """빼꼼하는 중에 마우스가 가까이 왔거나 깜짝 나와 있는가."""
        if not self.peeking():
            return False
        (w, h), (mx, my) = self.size_px(), self.cursor()
        return now - self.boo_at < BOO_SEC or abs(mx - self.anchor[1]) < w * 1.2 and abs(my - (self.anchor[2] - h / 2)) < h * .8

    def peek(self, dt, now):
        """얼굴만 내밀고 있다가 가끔 숨는다. 마우스가 오거나 할 말이 있으면 더 나온다."""
        side, _, foot = self.anchor
        area, (w, h) = self.screen(), self.size_px()
        if now > self.hide_at:
            if self.action == "work":
                self.hide_end = now + random.uniform(*HIDE_FOR)
            self.hide_at = now + random.uniform(*HIDE_EVERY)
        talks = self.alert_at is not None or now - self.pat_at < PAT_SEC or now - self.say_at < SAY_SEC or self.busy() or self.action in ("ask", "done", "error")
        want = ("full" if now - self.boo_at < BOO_SEC or now - self.fountain_at < effects.FOUNTAIN_SEC or now - self.evolve_at < EVOLVE_SEC + 3
                else "lean" if talks or self.greeting(now) else "hide" if now < self.hide_end else "peek")
        self.out += (PEEK[want] - self.out) * min(1, dt * 9)
        front, long = self.reach()
        self.dir = 1 if side == "left" else -1
        edge = area.left() if side == "left" else area.right() + 1
        self.x = edge + self.dir * (self.out * long - front) * self.scale - w / 2
        self.y0 = max(area.top(), min(self.floor(area), foot - h))
        self.gait = 0

    def home(self):
        """고정한 자리(왼쪽 위). 모니터가 없어졌으면 가장 가까운 화면 안."""
        (w, h), (_, cx, foot) = self.size_px(), self.anchor
        areas = [s.availableGeometry() for s in QApplication.screens()]
        a = min(areas, key=lambda a: max(a.left() - cx, cx - a.right(), 0) + max(a.top() - foot, foot - 1 - a.bottom(), 0))
        return max(a.left(), min(a.right() + 1 - w, cx - w / 2)), max(a.top(), min(a.bottom() + 1 - h, foot - h))

    def stay(self, dt, now):
        """고정한 자리에 있는다. 재주를 부리거나 놀다가 벗어났으면 걸어서 돌아온다."""
        gx, gy = self.home()
        dx, dy, step = gx - self.x, gy - self.y0, 90 * dt
        far = math.hypot(dx, dy)
        self.gait = 0
        if far > max(step, 1):
            self.x, self.y0 = self.x + dx / far * step, self.y0 + dy / far * step
            if abs(dx) > 4:
                self.dir = 1 if dx > 0 else -1
            self.moved_at, self.walked = now, self.walked + step / self.scale
            return
        self.x, self.y0 = gx, gy
        if now > self.next_look and self.action == "work":     # 가끔 이쪽을 쳐다보고, 가끔 돌아선다
            self.look_at, self.look_end = now, now + random.uniform(*LOOK_FOR)
            self.next_look = self.look_end + random.uniform(*LOOK_EVERY)
            if random.random() < .3:
                self.dir = -self.dir

    def boo(self):
        """화면 끝에서 깜짝 튀어나온다."""
        self.boo_at = time.monotonic()

    def sleep_now(self):
        """깨울 때까지 재운다."""
        self.slept, self.awake_until, self.play_until = True, -99, None
        self.jump_at = self.come_at = self.look_end = -99
        self.save()

    def floor(self, area):
        """그 모니터의 작업 표시줄 바로 위에 앉는 높이."""
        return area.bottom() + 1 - self.size_px()[1]

    def new_target(self):
        """다음에 헤엄쳐 갈 곳. all: 아무 모니터 아무 곳, taskbar: 모든 모니터의 작업 표시줄 위, bottom: 지금 모니터만."""
        w, _ = self.size_px()
        area = self.screen() if self.roam == "bottom" else random.choice(QApplication.screens()).availableGeometry()
        x = random.uniform(area.left(), max(area.left(), area.right() - w))
        if self.roam != "all":
            return x, self.floor(area)
        return x, random.uniform(area.top() + 20, max(area.top() + 20, self.floor(area)))

    def looking(self, now):
        """걷다가 가끔 멈춰서 이쪽을 쳐다본다."""
        if now < self.look_end:
            return True
        if now > self.next_look:
            if self.action == "work" and now - self.moved_at < .15 and now - self.jump_at > self.trick_sec() and self.hop() < .12:
                self.look_at, self.look_end = now, now + random.uniform(*LOOK_FOR)
            self.next_look = max(now, self.look_end) + (random.uniform(*LOOK_EVERY) if now < self.look_end else 0)
        return now < self.look_end

    def stroll(self):
        """걷는 동물은 고래보다 느긋하다. 토끼는 웅크릴 때 느리고 뛰는 동안 빠르다."""
        if self.pet not in walk.SIDE:
            return 1
        return walk.PACE.get(self.pet, walk.SLOW) * (1 if self.pet != "rabbit" else .5 if self.hop() < .18 else 1.25) if self.pet != "rabbit" or not props.MOONER \
            else (.17 if self.hop() < GROUND else 1.7) * self.scale ** .7      # 껑충: 바닥에서 잠깐 웅크렸다가 휙 난다

    def hop(self):
        """토끼가 이번 뜀에서 어디쯤인가(0~1). 다른 동물은 늘 0"""
        return self.walked / (LEAP_CELLS if props.MOONER else walk.HOP) % 1 if self.pet == "rabbit" else 0

    def aloft(self):
        """껑충 뛰는 토끼가 공중에서 어디쯤인가(0~1). 바닥에 있거나 멈췄으면 0"""
        if self.pet != "rabbit" or not props.MOONER or time.monotonic() - self.moved_at >= .15:
            return 0
        return max(0, self.hop() - GROUND) / (1 - GROUND)

    # ── 놀기 ──
    def coming(self, now):
        """멀리서 뛰어오는 중인가."""
        return 0 <= now - self.come_at < run.COME_SEC and now - self.evolve_at > EVOLVE_SEC

    def come(self):
        """멀어졌다가 이쪽으로 뛰어온다."""
        now = time.monotonic()
        self.wake()
        self.click.stop()
        self.close_popup()
        if self.peeking():
            self.boo()
        elif self.fall is None and not self.coming(now) and now - self.evolve_at > EVOLVE_SEC:
            self.come_at, self.jump_at, self.fountain_at, self.look_end = now, -99, -99, -99

    def play(self):
        """마우스 따라다니기를 켜고 끈다. 켜 둔 채 잊어도 PLAY_SEC 뒤에 저절로 끝난다."""
        now, on = time.monotonic(), self.play_until is None
        self.play_until, self.chasing = now + PLAY_SEC if on else None, False
        self.next_pounce, self.look_end, self.target = now + 1, -99, None
        self.say, self.say_at = "마우스를 따라갈게요!" if on else "재밌었어요!", now
        if on:
            if self.peeking():
                self.anchor = None
                self.save()
            self.wake()
            self.close_popup()

    def cursor(self):
        pos = QCursor.pos()
        return pos.x(), pos.y()

    def chase(self, dt, now):
        """마우스를 가리지 않게 바로 옆까지 따라가고, 옆에 있으면 가끔 폴짝 뛴다."""
        (w, h), (mx, my) = self.size_px(), self.cursor()
        areas = [s.availableGeometry() for s in QApplication.screens()]
        area = min(areas, key=lambda a: max(a.left() - mx, mx - a.right(), 0) + max(a.top() - my, my - a.bottom(), 0))
        side = -1 if self.x + w / 2 < mx else 1
        spots = [mx - w / 2 + s * (w / 2 + 20) for s in (side, -side)]
        gx = next((x for x in spots if area.left() <= x <= area.right() + 1 - w), spots[0])
        if self.pet in FLYING:
            gy = max(area.top(), min(self.floor(area), my - h / 2))
        else:                                  # 마우스와 같은 모니터에 들어서면 그 작업 표시줄 높이로
            here = area if area.left() <= self.x + w / 2 <= area.right() else self.screen()
            gy = self.y0 + max(-240 * dt, min(240 * dt, self.floor(here) - self.y0))
        dx, dy = gx - self.x, gy - self.y0
        far = math.hypot(dx, dy) if self.pet in FLYING else abs(dx)
        self.chasing = far > (4 if self.chasing else 30)       # 마우스가 조금 움직일 때마다 움찔거리지 않게
        self.gait = 1 if self.chasing else 0
        if self.pet not in FLYING:
            self.y0 = gy
        if self.chasing:
            k = min(1, max(110, min(800, far * 2.2)) * dt / far)
            self.x += dx * k
            if self.pet in FLYING:
                self.y0 += dy * k
            if abs(dx) > 8:
                self.dir = 1 if dx > 0 else -1
        else:
            self.dir = 1 if mx > self.x + w / 2 else -1
            if now > self.next_pounce:
                self.pounce_at, self.next_pounce = now, now + random.uniform(*POUNCE_EVERY)

    def drop_down(self, dt, now):
        """공중에서 놓이면 그 모니터의 작업 표시줄 위까지 떨어진다. 세게 닿으면 한 번 통 튄다."""
        floor = self.floor(self.screen())
        self.fall += FALL_GRAVITY * dt
        self.y0 += self.fall * dt
        if self.y0 < floor:
            return
        self.y0 = floor
        if self.fall > 500:
            self.land_at, self.fall = now, -self.fall * .22
        else:
            self.fall = None

    def swim(self, dt):
        """깨어 있으면 돌아다니고, 쉴 때는 작업 표시줄 위로 내려가 방해되지 않게 있는다."""
        w, _ = self.size_px()
        if self.action == "work":
            step = self.pace() * dt * self.stroll() * (1.6 if time.monotonic() - self.jump_at < self.trick_sec() else 1)
            follow = self.roam != "all"
            if self.target is None or math.dist(self.target, (self.x, self.target[1] if follow else self.y0)) <= step + 1:
                self.target = self.new_target()
            goal = self.target
            if follow:                         # 지금 있는 모니터의 작업 표시줄 높이를 따른다(모니터마다 높이가 달라도 맞게)
                line = self.floor(self.screen())
                self.y0 += max(-240 * dt, min(240 * dt, line - self.y0))
                goal = goal[0], self.y0
        elif self.action in ("sleep", "offline", "full"):
            self.target, step = None, 60 * dt
            area = self.screen()
            goal = max(area.left(), min(area.right() - w, self.x)), self.floor(area)
        else:
            return
        dx, dy = goal[0] - self.x, goal[1] - self.y0
        far = math.hypot(dx, dy)
        if far <= step or far < .5:
            self.x, self.y0 = goal
            return
        self.x += dx / far * step
        self.y0 += dy / far * step
        if abs(dx) > 8:
            self.dir = 1 if dx > 0 else -1

    def size_px(self):
        w, h = sprite.size(self.stage)
        return w * self.scale, h * self.scale

    # ── 움직임 ──
    def tick(self):
        now, wall = time.monotonic(), time.time()
        dt, self.last = min(.1, now - self.last), now
        if self.away:                          # 배달하러 나간 동안은 쉰다
            return
        self.action, self.item = (self.demo, None) if self.demo else self.think(wall)
        if self.slept and self.action == "work":
            self.action = "sleep"
        if self.action in ASLEEP and now < self.awake_until and not self.slept:
            self.action = "work"
        if self.play_until is not None:
            self.action, self.item = "work", None              # 노는 동안에는 할 일이 있어도 마우스를 따라간다
            if now > self.play_until:
                self.play()
        elif self.action in ASLEEP and self.coming(now):
            self.action = "work"
        self.update_stage(now)
        self.on_tick(now, wall)
        self.update_alert(now)
        if self.alert_at is not None and self.action in ASLEEP:
            self.action = "work"               # 말하는 동안에는 눈을 뜬다
        self.update_effects(now, wall)
        if self.hosting and not self.slept:    # 손님이 있으면 멈춰서 같이 본다
            self.awake_until = max(self.awake_until, now + 2)
            if not self.anchor and self.play_until is None:
                self.look_end = max(self.look_end, now + .5)
        still = self.pet in props.STILL and now - self.jump_at < self.trick_sec()
        if self.fall is not None:
            if not self.press:
                self.drop_down(dt, now)
        elif self.peeking():
            if not self.press:
                self.peek(dt, now)
        elif still and self.pet == "squirrel" and props.GLIDER:
            self.travel(now - self.jump_at, props.flown, props.FLY)
        elif still and self.pet == "capybara":
            self.travel(now - self.jump_at, props.ambled, props.AMBLE)
        elif still and self.pet == "penguin" and props.SLIDER:
            self.travel(now - self.jump_at, props.skidded, props.SKID)
        elif still and self.pet == "rabbit" and props.MOONER:
            self.travel(now - self.jump_at, props.flew, props.FLIGHT)
        elif still and self.pet == "cat" and props.CLIMBER:
            self.travel(now - self.jump_at, props.climbed, props.WALK_ON)
        elif self.anchor and self.play_until is None:
            if not self.press and not self.coming(now):
                self.stay(dt, now)
        elif self.hosting and self.play_until is None:
            self.gait = 0
        elif not self.press and not self.click.isActive() and not self.busy() and not still and not self.coming(now) and self.alert_at is None and now - self.evolve_at > EVOLVE_SEC \
                and now - self.fountain_at > effects.FOUNTAIN_SEC and now - self.pat_at > PAT_SEC:
            before, facing = self.x, self.dir
            if self.play_until is not None:
                self.chase(dt, now)
            else:
                self.wander(dt, now, facing)
            if abs(self.x - before) > .02:
                self.moved_at = now            # 뛸 때는 발이 뒤로 가는 것처럼 보이지 않게 한 번에 두 장면까지만 넘긴다
                self.walked += min(abs(self.x - before) / self.scale, 2 if self.play_until is not None else 99)
        else:
            self.gait = 0
        self.place()
        self.update()

    def travel(self, t, gone, path):
        """담이나 나무는 제자리에 있고 창이 동물을 따라간다. gone(t): 나아간 칸 수. 시작할 때 앞이 모자라면 돌아선다."""
        px = gone(t) * self.scale
        if self.trick_from[0] != self.jump_at:
            area, far = self.screen(), path[-1][1] * self.scale
            left, right = area.left(), area.right() + 1 - self.size_px()[0]
            if (right - self.x if self.dir > 0 else self.x - left) < far < right - left:
                self.dir = -self.dir
            self.trick_from = self.jump_at, self.x - self.dir * px
        if not self.press:
            self.x = self.trick_from[1] + self.dir * px
        self.gait = 0

    def wander(self, dt, now, facing):
        """혼자 돌아다니다가 가끔 멈춰서 쳐다본다."""
        want = 0 if self.looking(now) or now - self.turn_at < TURN_SEC else 1
        self.gait += max(-dt / .35, min(dt / .35, want - self.gait))
        if self.gait > 0:
            self.swim(dt * self.gait)
        if self.dir != facing and self.pet in walk.SIDE:       # 정면을 거쳐서 돌아선다
            self.turn_at, self.gait = now, 0

    def update_stage(self, now):
        """단계를 맞춘다. 커질 때만 진화 연출을 한다(시작 직후와 단계가 내려갈 때는 조용히)."""
        target = self.fixed_stage if self.fixed_stage is not None else self.auto_stage()
        if target is None:
            return
        if target != self.stage:
            if self.known and target > self.stage:
                self.old_stage, self.evolve_at = self.stage, now
            (w, h), self.stage = self.size_px(), target
            nw, nh = self.size_px()
            self.x, self.y0 = self.x + (w - nw) / 2, self.y0 + h - nh
        self.known = True

    def update_effects(self, now, wall):
        """돌아다니는 동안 가끔 재주를 부린다."""
        if now > self.next_jump:
            busy = (self.press or self.play_until is not None or self.coming(now) or self.alert_at is not None or self.fall is not None or self.click.isActive() or self.busy() or now - self.evolve_at < EVOLVE_SEC + 3
                    or now - self.fountain_at < effects.FOUNTAIN_SEC)
            if self.waves and self.action == "work" and not busy and not self.anchor:
                self.auto_trick(now)
            self.next_jump = now + random.uniform(*JUMP_EVERY)

    def bob(self):
        """바닥에서 떠 있는 높이(px)"""
        t, c = time.monotonic(), self.scale
        if self.action in ("ask", "done") or t - self.pat_at < 1 or self.alert_at is not None and t - self.alert_at < ALERT_SEC:
            return abs(math.sin(t * 6)) * 12
        if t - self.pounce_at < POUNCE_SEC:
            return math.sin(math.pi * (t - self.pounce_at) / POUNCE_SEC) * 12 * c
        if self.pet == "whale":
            return 3 + math.sin(t * (1.2 if self.action != "work" else 2.4)) * 3
        if self.pet == "bee":
            return 8 * c if self.action == "sleep" else 0 if self.action in ASLEEP else (5 + 2 * math.sin(t * 3)) * c
        if t - self.moved_at < .15:            # 토끼는 깡충깡충. 나머지는 걷는 그림 안에서 몸이 오르내린다
            return 60 * self.aloft() * (1 - self.aloft()) * c if props.MOONER else math.sin(math.pi * self.hop()) * 6 * c
        return 0

    def place(self):
        w, h = self.size_px()
        left = self.x + w / 2 - WIN_W / 2
        if self.peeking():                     # 창을 화면 끝에 맞춰 숨은 몸이 옆 모니터에 보이지 않게 한다
            area = self.screen()
            left = area.left() if self.anchor[0] == "left" else area.right() + 1 - WIN_W
        self.move(round(left), round(self.y0 + h / 2 - WIN_H / 2))

    def may_show(self, remote=False):
        """숨기기로 했거나 다른 앱이 전체 화면이면 아니다."""
        return time.monotonic() > self.hidden_until and (self.demo is not None or remote or remote_app() or not fullscreen_app(int(self.winId())))

    def check_visible(self):
        remote = self.demo is None and remote_app()
        show = not self.away and self.may_show(remote)
        if show != self.isVisible():
            self.setVisible(show)
        if show and remote:                    # 전체 화면 가상머신이 위를 덮으면 다시 앞으로. 입력은 빼앗지 않는다
            ctypes.windll.user32.SetWindowPos(ctypes.c_void_p(int(self.winId())), ctypes.c_void_p(-1), 0, 0, 0, 0, 0x13)

    def idle(self):
        return idle_sec()

    def every_second(self):
        self.check_visible()
        if self.post:
            self.post.next()
        if self.demo is None:
            self.check_alerts(datetime.now(), idle_sec())
        if self.demo is None and self.isVisible():
            before, self.minutes = self.minutes, self.minutes + 1 / 60
            if int(before / 5) != int(self.minutes / 5):       # 5분마다 저장
                self.save()

    # ── 알림 ──
    def check_alerts(self, now, idle=0):
        found = self.reminders.check(now, self.isVisible(), idle)
        if found:
            self.alerts += found
            self.save()

    def flashed(self, name, hwnd=None):
        """작업 표시줄에서 name의 창 hwnd가 깜박였다."""
        if name in TEAMS:
            self.teams_window = hwnd
        if self.reminders.data["teams"] and self.isVisible() and not self.reminders.is_quiet(datetime.now()) \
                and self.teams.flashed(name, time.monotonic()):
            self.alerts.append((TEAMS_TEXT, False))

    def teams_shown(self):
        return self.alert_at is not None and self.alerts[0][0] == TEAMS_TEXT

    def tell(self, text, stay=False):
        """말풍선으로 알린다. stay: 누를 때까지 남긴다."""
        self.alerts.append((text, stay))

    def update_alert(self, now):
        """맨 앞 알림을 말풍선에 띄우고, 시간이 다 되면 재주를 부리며 넘어간다."""
        if self.alert_at is None:
            if self.alerts and not self.press and self.fall is None and not self.busy() and not self.coming(now) and now - self.jump_at > self.trick_sec() \
                    and now - self.evolve_at > EVOLVE_SEC + 3 and now - self.fountain_at > effects.FOUNTAIN_SEC:
                self.alert_at = now
        elif not self.alerts[0][1] and now - self.alert_at > (TEAMS_SEC if self.alerts[0][0] == TEAMS_TEXT else ALERT_SEC):
            self.dismiss()

    def dismiss(self):
        self.alerts, self.alert_at = self.alerts[1:], None
        if not self.alerts:
            self.jump(wake=False)

    def quiet(self, hours=None, off=False):
        if off:
            self.reminders.data["quiet"] = 0
        else:
            self.reminders.quiet_for(datetime.now(), hours)
            self.alerts, self.alert_at = [a for a in self.alerts if a[1]], None      # 이미 알린 타이머와 메모는 남긴다
        self.save()

    def toggle_alert(self, key):
        self.reminders.data[key] = not self.reminders.data[key]
        self.reminders.used = 0
        self.save()

    def ask(self, dialog, done):
        """입력 창을 하나만 띄운다."""
        if self.dialog:
            self.dialog.close()
        self.dialog = dialog
        dialog.accepted.connect(lambda: (done(dialog.values()), self.save()))
        dialog.finished.connect(lambda _: setattr(self, "dialog", None) if self.dialog is dialog else None)
        dialog.show()

    def ask_day(self):
        self.ask(DayDialog(self.reminders.data), self.reminders.data.update)

    def ask_note(self):
        soon = datetime.now() + timedelta(minutes=30)
        self.ask(NoteDialog(f"{soon:%H:%M}"), lambda v: self.reminders.add_note(datetime.now(), *v))

    def start_timer(self, minutes):
        self.reminders.start_timer(datetime.now(), minutes)
        self.save()

    def drop_reminder(self, note=None):
        if note is None:
            self.reminders.data["timer"] = None
        elif note in self.reminders.data["notes"]:
            self.reminders.data["notes"].remove(note)
        self.save()

    def alert_menu(self, m):
        d, now = self.reminders.data, datetime.now()
        sub = m.addMenu("알림")
        for key, label in (("hourly", "정각 알림 (평일 9~18시)"), ("lunch", f"점심 알림 ({d['lunch_at']})"),
                           ("leave", f"퇴근 알림 ({d['leave_at']})"), ("rest", f"쉬는 시간 알림 ({REST_MIN}분마다)"),
                           ("teams", "Teams 알림 (작업 표시줄이 깜박일 때)")):
            a = sub.addAction(label, lambda k=key: self.toggle_alert(k))
            a.setCheckable(True)
            a.setChecked(d[key])
        sub.addAction("점심·퇴근 시간 입력…", self.ask_day)
        sub.addSeparator()
        timer = sub.addMenu("타이머")
        for n in TIMERS:
            timer.addAction(f"{n}분", lambda v=n: self.start_timer(v))
        if d["timer"]:
            left = max(1, math.ceil((d["timer"]["end"] - now.timestamp()) / 60))
            timer.setTitle(f"타이머 ({left}분 남음)")
            timer.addSeparator()
            timer.addAction("타이머 끄기", lambda: self.drop_reminder())
        notes = sub.addMenu(f"메모 알림 ({len(d['notes'])}개)" if d["notes"] else "메모 알림")
        notes.addAction("새 메모…", self.ask_note)
        if d["notes"]:
            notes.addSeparator()
            for n in d["notes"]:
                when = datetime.fromtimestamp(n["at"])
                day = "" if when.date() == now.date() else "내일 " if when.date() == now.date() + timedelta(days=1) else f"{when:%m/%d} "
                notes.addAction(f"지우기: {day}{when:%H:%M} {n['text']}".replace("&", "&&"), lambda v=n: self.drop_reminder(v))
        quiet = m.addMenu("조용히 하기")
        if self.reminders.is_quiet(now):
            end = datetime.fromtimestamp(d["quiet"])
            quiet.setTitle(f"조용히 하는 중 ({'오늘 하루' if end.date() > now.date() and end.hour == end.minute == 0 else f'{end:%H:%M}까지'})")
            quiet.addAction("다시 알림 받기", lambda: self.quiet(off=True))
            quiet.addSeparator()
        quiet.addAction("1시간", lambda: self.quiet(1))
        quiet.addAction("오늘 하루", lambda: self.quiet())

    # ── 그리기 ──
    def frame(self):
        t, a = time.monotonic(), self.action
        rate = 7 if a == "done" else self.work_rate() if a == "work" else 2
        eye = EYE[a]
        if a == "work":
            eye = "closed" if t % 4 < .15 else "open"
        spout = 0 if a in ("sleep", "offline", "full") else self.breath()
        stage, white, since = self.stage, False, t - self.evolve_at
        if since < EVOLVE_SEC - .6:            # 하얀 실루엣으로 깜빡이며 두 모습을 오간다. 갈수록 빨라진다
            white, eye = True, "closed"
            stage = self.stage if int(since * (2 + since * 4)) % 2 else self.old_stage
        elif since < EVOLVE_SEC + 2 or t - self.fountain_at < effects.FOUNTAIN_SEC or t - self.jump_at < self.trick_sec() \
                or t - self.pounce_at < POUNCE_SEC or self.coming(t) and t - self.come_at > run.ARRIVE + .3:
            eye = "happy"
        front = (t < self.look_end and self.gait == 0 or t - self.turn_at < TURN_SEC) and a == "work" and not white and not t - self.jump_at < self.trick_sec()
        peeks = self.peeking() and not white
        if peeks:
            front = True
            if eye == "open" and self.greeting(t):
                eye = "happy"
        if self.pet == "whale":
            args = int(t * rate) % 4, eye, round(spout, 1), a == "full", stage, self.theme, white, front or self.coming(t)
        else:                                  # 걷거나 재주를 부릴 때만 발을 움직인다. 벌은 깨어 있으면 늘 날갯짓한다
            jump, pose = t - self.jump_at, ""
            if jump < self.trick_sec():
                rate, pose = 10, props.pose(self.pet, jump, 1, 90, 60)[3]
            asleep = a in ASLEEP and not jump < self.trick_sec()
            moving = self.pet == "bee" and not asleep or jump < self.trick_sec() and pose != "hold" or t - self.moved_at < .15
            step = int(t * (14 if self.pet == "bee" else rate)) % 2 if moving else 0
            if self.pet in walk.SIDE and a == "work" and t - self.moved_at < .1 and not front and not white and not jump < self.trick_sec():
                pose, step = "walk", int(self.hop() * 4 if self.pet == "rabbit" else self.walked % walk.FRAMES)
            elif front:
                pose = "look"
            if self.coming(t) and not white:
                since = t - self.come_at
                pose, step = ("run", int((since - run.AWAY) * 18) % run.FRAMES) if run.AWAY <= since < run.ARRIVE else ("look", step if self.pet == "bee" else 0)
            if peeks:
                pose, step, asleep = self.front_pose(), step if self.pet == "bee" else 0, False
            elif pets.is_traced(self.pet):                           # 따온 그림에는 옆모습과 정면만 있다
                own = pets.traced.SPRITES[self.pet]
                if pose == "walk" and not jump < self.trick_sec():
                    step = int(self.walked / own["step"]) % len(own["walk"]) if own["step"] else (self.hop() >= GROUND) + (self.hop() >= .36) + (self.hop() >= .74)
                elif pose != "run":                                  # 펭귄은 옆으로 미끄러지는 재주도 옆모습으로 한다
                    trick = jump < self.trick_sec()
                    side = self.pet == "penguin" if trick else a == "work" and not front and not self.coming(t)
                    glides = trick and self.pet == "squirrel"
                    eye = "open" if glides else eye
                    if trick and pose[-1:].isdigit():                # 뛰는 자세는 몇 번째 장면인지 함께 온다
                        pose, step, eye = pose[:-1], int(pose[-1]), "open"
                    elif trick and self.pet in ("rabbit", "capybara"):
                        eye, step = "happy" if pose == "front" else "open", 0
                    elif trick and self.pet == "cat":                  # 담 위에서 걷다가 앉아서 웃으며 본다
                        eye = eye if pose == "front" else "open"
                        step = int(props.climbed(jump) / own["step"]) % len(own["walk"]) if pose == "walk" else 0
                    elif trick and self.pet == "hamster":            # 바퀴 안에서 옆으로 달린다. 바퀴가 빨라지면 발도 빨라진다
                        eye = "closed" if props.WHIRL < jump < props.CALM else "happy" if pose == "front" else "open"
                        step = int(props.turned(jump) * props.RIM / max(.5, own["step"])) % len(own["walk"]) if pose == "walk" else 0
                    elif trick and self.pet == "penguin":            # 바둥거리고, 어질어질하고, 일어나 멋쩍게 웃는다
                        eye = "closed" if props.FALL + .15 < jump < props.RISE else "happy" if pose == "front" else "open"
                        step = int(jump * (22 if jump > props.WOBBLE else 13)) % 8 if pose == "walk" else 0
                    else:
                        pose, step = pose if glides else "stand" if side else "front", int(jump * 12) % 8 if glides else 0
                        step = step if pose == "walk" else 0
            args = self.pet, step, eye, stage, white, "rest" if asleep else pose, self.color
        traced = pets.is_traced(self.pet)
        big = max(2, math.ceil(self.scale * self.devicePixelRatioF())) if traced else 1
        key = args + (big, self.dir < 0)
        if key not in self.cache:
            if len(self.cache) > 300:
                self.cache.clear()
            im = sprite.draw(*args) if self.pet == "whale" else pets.draw(*args)
            if big > 1:                        # 1.25배처럼 어중간한 크기에서도 칸이 고르게 보이도록 키워 두고 줄여 그린다
                im = pets.traced.scaled(im, self.pet, args[5], big)
            img = QImage(im.tobytes(), im.width, im.height, im.width * 4, QImage.Format.Format_RGBA8888).copy()
            img.setDevicePixelRatio(big)
            self.cache[key] = img.flipped(Qt.Orientation.Horizontal) if key[-1] else img
        return self.cache[key]

    def bubble_lines(self):
        """말풍선 문구. 평소에는 비워 둔다."""
        if self.busy():
            return []
        since = time.monotonic() - self.evolve_at
        if 0 < since < EVOLVE_SEC + 3:
            if since > EVOLVE_SEC - .6:
                return ["진화했어요!", self.stage_names()[self.stage]] + self.evolve_note()
            return [f"{pets.PETS[self.pet][0]}의 몸이 빛나요…"]
        if time.monotonic() - self.fountain_at < effects.FOUNTAIN_SEC - .8:
            return []                          # 뿌리는 것과 겹치지 않게 다 뿌리고 나서 말한다
        if self.alert_at is not None:
            text, stay = self.alerts[0]
            return wrap(text) + (["누르면 답장해요 (동물을 누르면 닫혀요)"] if isinstance(text, Said) else ["누르면 닫혀요"] if stay else ["더블클릭하면 열려요"] if text == TEAMS_TEXT else [])
        if time.monotonic() - self.say_at < SAY_SEC and not self.coming(time.monotonic()):
            return [self.say]
        return [x for x in self.bubble_text() if x]

    def paintEvent(self, _):
        p = QPainter(self)
        w, h = self.size_px()
        frame = self.frame()
        fine = frame.devicePixelRatio()
        fw, fh = frame.width() * self.scale / fine, frame.height() * self.scale / fine
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, fine > 1)
        left = self.x - self.pos().x()
        rest = self.y0 - self.pos().y()
        top = rest - self.bob()
        now, c = time.monotonic(), self.scale
        colors = sprite.THEMES[self.theme][1]
        water, light, deep = colors[8], colors[9], colors[3] if self.theme == "mono" else (86, 170, 236)
        jump = now - self.jump_at
        jumping, tilt = 0 <= jump < self.trick_sec(), 0
        whale, shift, squash = self.pet == "whale", 0, 1
        foot, mid, zoom = rest + h, left + w / 2, 1
        if self.coming(now) and not self.press:
            since = now - self.come_at
            zoom = run.zoom(since)
            if zoom > 1:                       # 큰 크기로 쓸 때도 창 밖으로 잘리지 않게
                zoom = 1 + (zoom - 1) * min(1, max(0, (foot - 4) / (run.GH * c) - 1) / (run.NEAR - 1))
            hop = 14 * math.sin(math.pi * since / run.AWAY) if since < run.AWAY else 0
            ground = foot - max(0, 1 - zoom) * 20 * c              # 멀수록 조금 위에 있다
            top = ground - h - hop * c - (self.bob() * zoom if self.pet in FLYING else 0)
            tilt = run.tilt(self.pet, since)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(20, 24, 40, 46))
            p.drawEllipse(QRectF(mid - 12 * c * zoom, ground - 2.4 * c * zoom, 24 * c * zoom, 4 * c * zoom))
        half = min(int(WIN_W / 2 / c) - 1, max(38, round(w / c)))
        seen = mid                             # 말풍선 꼬리와 하트가 향하는 곳. 빼꼼할 때는 보이는 얼굴
        if self.peeking():
            show = max(12, self.out * self.reach()[1] * c / 2)
            seen = show if self.dir > 0 else WIN_W - show
        p.save()
        room, wide = (rest + h - 4) / c, WIN_W / 2 / c            # 발에서 창 위까지, 가운데에서 창 옆까지(칸)
        if jumping and whale:
            down, tilt = effects.jump_pose(jump, h, min(h * .4 + 48 * c, rest - 8))
            edge = max(0, 1 - jump / .3, (jump - effects.JUMP_SEC + .3) / .3)      # 평소의 둥실거림과 이어지게
            top = rest + down - self.bob() * edge
            effects.waves(p, jump, mid, foot, half, c, water, light, deep, self.dir, True)
            p.setClipRect(QRectF(0, 0, WIN_W, foot))                             # 수면 아래는 보이지 않는다
        elif jumping:
            dx, up, tilt, _ = props.pose(self.pet, jump, c, room, wide)
            edge = max(0, 1 - jump / .3, (jump - self.trick_sec() + .3) / .3)
            shift, top = dx * self.dir * c, rest - up * c - self.bob() * edge
            props.scenery(p, self.pet, jump, mid, foot, c, self.dir, True, room, wide)
            if self.pet == "penguin":
                p.setClipRect(QRectF(0, 0, WIN_W, foot))
        elif not whale and self.action == "sleep":                               # 새근새근
            squash = .95 + .03 * math.sin(now * 2)
            if self.pet == "bee":
                props.stamp(p, "bed", mid, foot, c)
        if self.fall is not None and not self.press:
            top, tilt = rest, max(-12, min(28, self.fall / 40))                  # 빠를수록 머리가 아래로
        elif self.peeking():                   # 고개를 기울여 내다보고, 반가우면 살랑살랑 흔든다
            tilt = PEEK_TILT + (4 * math.sin(now * 5) if self.greeting(now) else 0)
        elif now < self.look_end and not jumping and self.action == "work":      # 쳐다보며 고개를 갸웃한다
            tilt = 7 * effects._smooth((now - self.look_at - .7) / .3) * effects._smooth((self.look_end - .3 - now) / .3)
        elif self.pet == "rabbit" and props.MOONER and now - self.moved_at < .1 and not jumping:      # 껑충: 박찰 때 들리고 내릴 때 숙인다
            k = self.aloft()
            tilt = -19 * math.cos(math.pi * k) * props.ramp(k, 0, .12) * (1 - .6 * props.ramp(k, .85, 1))
            squash = 1 - .1 * math.sin(math.pi * min(1, self.hop() / GROUND))
        elif self.pet == "penguin" and now - self.moved_at < .1 and not jumping:  # 뒤뚱뒤뚱
            tilt = 5 * math.sin(2 * math.pi * self.walked / walk.FRAMES) * self.gait
        fw, fh = fw * zoom, fh * zoom
        p.translate(mid + shift, top + h - fh * squash / 2)
        p.rotate(tilt * self.dir)
        p.drawImage(QRectF(-fw / 2, -fh * squash / 2, fw, fh * squash), frame)
        p.restore()
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        if jumping and not whale:
            props.scenery(p, self.pet, jump, mid, foot, c, self.dir, False, room, wide)
        elif jumping:
            effects.waves(p, jump, mid, foot, half, c, water, light, deep, self.dir, False)
            effects.splashes(p, jump, mid, foot, c, water, light)
        if now - self.land_at < SPLASH_SEC:
            effects.landing(p, now - self.land_at, mid, foot, c, *((water, light) if self.pet in ("whale", "penguin") else (props.DUST, props.SAND)))
        burst = now - self.fountain_at
        if burst < effects.FOUNTAIN_SEC and not whale:
            props.throw(p, self.pet, burst, seen, top + h * .3, c, rest + h)
        elif burst < effects.FOUNTAIN_SEC:
            hx, hy = sprite.hole(self.stage)
            hx = hx if self.dir > 0 else sprite.size(self.stage)[0] - hx
            effects.fountain(p, burst, left + hx * c, top + hy * c, c, water, light, rest + h)
        props.hearts(p, now - self.pat_at, seen, top + h * .2, c)
        font = QFont("Malgun Gothic", 9)
        if self.action == "sleep" and not self.busy() and not jumping:
            p.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
            p.setPen(QColor(62, 115, 192))
            n = int(time.monotonic() * .8) % 4
            for i in range(n):
                p.drawText(QPoint(round((seen + self.dir * 8 - (24 if self.dir < 0 else 0) if self.peeking() else left + w * (.25 if self.dir < 0 else .7)) + i * 8), round(top + h * .36 - i * 9)), "z")
        lines = self.bubble_lines()
        self.bubble_rect = QRect()
        if lines:
            p.setFont(font)
            fm = QFontMetrics(font)
            bw, bh = max(fm.horizontalAdvance(x) for x in lines) + 28, fm.height() * len(lines) + 16
            area = self.screen()
            low = max(2, area.left() - self.pos().x() + 4)
            high = min(WIN_W, area.right() - self.pos().x()) - bw - 12
            bx = max(low, min(high, seen - bw / 2))
            by = rest - 22 - bh
            if self.pos().y() + by - 10 < area.top():       # 화면 맨 위면 아래에 띄운다
                by = rest + h + 14
            self.bubble_rect = QRect(round(bx), round(by), round(bw), round(bh))
            style = props.bubble_style(self.pet, colors, self.color)
            props.bubble(p, bx, by, bw, bh, max(bx + 16, min(bx + bw - 16, seen)), by > rest, style)
            p.setPen(QColor(*style[3]))
            for i, line in enumerate(lines):
                p.drawText(self.bubble_rect.left() + 12, self.bubble_rect.top() + 7 + fm.ascent() + i * fm.height(), line)
        self.paint_more(p, left, top, w, h, bool(lines) or jumping or burst < effects.FOUNTAIN_SEC)
        p.end()

    # ── 마우스 ──
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.press = (e.globalPosition(), self.x, self.y0, e.position().toPoint())
            self.dragging = False

    def mouseMoveEvent(self, e):
        if not self.press:
            return
        d = e.globalPosition() - self.press[0]
        if self.dragging or d.manhattanLength() > 5:
            self.dragging, self.jump_at, self.come_at = True, -99, -99
            if self.peeking():                 # 끌어내면 다시 돌아다닌다. 고정한 동물은 놓은 자리에 다시 고정된다
                self.anchor = None
            self.x = self.press[1] + d.x()
            self.y0 = self.press[2] + d.y()

    def mouseReleaseEvent(self, e):
        if not self.press or e.button() != Qt.MouseButton.LeftButton:
            return
        start, self.press = self.press[3], None
        if self.dragging:
            self.dragging, self.target = False, None
            self.drop()
        elif self.alert_at is not None:
            if self.teams_shown():             # 더블클릭인지 기다렸다가 닫는다
                self.teams_click.start()
            elif isinstance(self.alerts[0][0], Said) and self.bubble_rect.contains(start):
                said = self.alerts[0][0]
                self.alerts, self.alert_at = self.alerts[1:], None
                self.post.answer_said(said)
            else:
                self.dismiss()
        elif self.click_bubble(start):
            pass
        elif self.busy():
            self.close_popup()
        else:
            self.click.start()

    def mouseDoubleClickEvent(self, e):
        """더블클릭하면 언제든 재주를 부린다. Teams 말풍선 위에서는 Teams를 열고, 다른 말풍선 위에서는 아무것도 하지 않는다."""
        if e.button() == Qt.MouseButton.LeftButton and self.teams_shown() and self.bubble_rect.contains(e.position().toPoint()):
            self.teams_click.stop()
            open_teams(self.teams_window)
            self.dismiss()
        elif e.button() == Qt.MouseButton.LeftButton and not self.bubble_rect.contains(e.position().toPoint()):
            self.jump()

    def wake(self):
        """자는 동물을 깨운다. 이미 깨어 있으면 이 시간까지는 자지 않는다."""
        self.awake_until, self.target = time.monotonic() + AWAKE_SEC, None
        if self.slept:
            self.slept = False
            self.save()

    def jump(self, wake=True):
        """지금 점프. 자고 있으면 깨우고, 자동 점프를 꺼 두었어도 한다. 점프나 진화 중이면 그대로 둔다."""
        now = time.monotonic()
        if wake:
            self.wake()
        self.click.stop()
        self.close_popup()
        if (self.anchor or self.slept) and not wake:           # 머무는 동안에는 시킬 때만 재주를 부린다
            return
        if self.peeking():
            self.boo()
            return
        if self.fall is not None or now - self.jump_at < self.trick_sec() or now - self.evolve_at < EVOLVE_SEC:
            return
        self.jump_at, self.fountain_at, self.look_end, self.come_at = now, -99, -99, -99
        self.next_jump = now + random.uniform(*JUMP_EVERY)

    def drop(self):
        """끌어다 놓으면 그 모니터의 작업 표시줄 위로 떨어진다. 화면 끝이면 빼꼼하고, 고정 중이면 그 자리에 있는다. 화면 전체를 다니는 방식은 메뉴에서만 고른다."""
        area, (w, _) = self.screen(), self.size_px()
        if self.x < area.left() or self.x + w > area.right() + 1:      # 화면 끝에 걸쳐 놓으면 숨어서 빼꼼한다
            self.peek_from("left" if self.x < area.left() else "right")
            return
        if self.anchor:
            self.pin()
            return
        self.x = max(area.left(), min(area.right() + 1 - w, self.x))
        self.fall = 0
        if self.roam == "all":
            self.roam = "taskbar"
        self.save()

    def build_menu(self):
        m = QMenu(self)
        if self.post:
            self.post.menu(m)
        self.menu_top(m)
        a = m.addAction("놀아주기 (마우스 따라오기)", self.play)
        a.setCheckable(True)
        a.setChecked(self.play_until is not None)
        m.addAction("이리 와! (멀리서 뛰어오기)", self.come)
        m.addAction("깨우기 (더블클릭)", self.wake)
        for label, on, start, stop in (("재우기 (깨울 때까지)", self.slept, self.sleep_now, self.wake),
                                       ("여기에 고정", self.anchor is not None and not self.peeking(), self.pin, self.release),
                                       ("화면 끝에서 빼꼼하기", self.peeking(), lambda: self.peek_from(self.near_side()), self.release)):
            a = m.addAction(label, stop if on else start)
            a.setCheckable(True)
            a.setChecked(on)
        m.addSeparator()

        def choices(title, key, options):
            sub = m.addMenu(title)
            group = QActionGroup(sub)
            for value, label, icon in options:
                a = sub.addAction(label, lambda v=value: self.choose(key, v))
                a.setCheckable(True)
                a.setChecked(getattr(self, key) == value)
                group.addAction(a)
                if icon:
                    a.setIcon(icon)

        def swatch(rgb):
            pix = QPixmap(14, 14)
            pix.fill(QColor(*rgb[:3]))
            return QIcon(pix)

        choices("동물", "pet", [(k, v[0], None) for k, v in pets.PETS.items()])
        if self.pet == "whale":
            options = [(k, v[0], swatch(v[1][1])) for k, v in sprite.THEMES.items()]
        else:
            options = [(k, v[0], swatch(v[1])) for k, v in pets.COLORS[self.pet].items()]
        choices("색", "color", options)
        choices("크기", "scale", [(v, label, None) for v, label in SCALES])
        choices("모습", "fixed_stage", [(None, self.AUTO_STAGE, None)]
                + [(i, name, None) for i, name in enumerate(self.stage_names())])
        choices("다니는 곳", "roam", [("taskbar", "모든 모니터의 작업 표시줄 위", None),
                                      ("bottom", "지금 모니터의 작업 표시줄 위", None), ("all", "화면 전체", None)])
        m.addSeparator()
        a = m.addAction("가끔 자동으로 재주 부리기", lambda: self.choose("waves", not self.waves))
        a.setCheckable(True)
        a.setChecked(self.waves)
        self.alert_menu(m)
        m.addSeparator()
        _, _, _, trick, burst = pets.PETS[self.pet]
        m.addAction(f"지금 {burst}", lambda: setattr(self, "fountain_at", time.monotonic()))
        m.addAction("깜짝 나오기 (더블클릭)" if self.peeking() else f"지금 {trick} (더블클릭)", lambda: self.jump())
        m.addSeparator()
        a = m.addAction("로그인할 때 자동 시작", self.toggle_autostart)
        a.setCheckable(True)
        a.setChecked(bool(autostart.read()))
        if self.updater:
            self.claude_menu(m)
            self.updater.menu(m)
        m.addAction("1시간 숨기기", self.snooze)
        m.addAction("종료", QApplication.quit)
        return m

    # ── Claude 사용량(원하는 사람만) ──
    def claude_menu(self, m):
        if FROZEN:                             # 기록을 모으는 um-hook.exe가 exe 판에만 있다
            m.addAction("Claude 사용량 연결…", self.connect_claude)

    def connect_claude(self):
        """동의하면 Claude Code 설정에 등록하고, 사용량을 보여 주는 모습(claude_pet.py)으로 다시 켠다."""
        if not confirm("Claude 사용량을 보려면 이 PC의 Claude Code 설정에 연결해야 해요.\nClaude를 쓰지 않으면 연결하지 않아도 돼요.\n\n"
                       "• 설정 파일(.claude\\settings.json)에 사용량 기록 항목을 더해요. 원래 파일은 백업해요.\n"
                       "• 기록은 이 PC에만 저장하고 밖으로 보내지 않아요.\n"
                       "• Claude 데스크톱 앱에서는 사용량을 확인할 때 토큰을 조금 써요.\n\n"
                       "메뉴에서 언제든 끊을 수 있어요.", "연결하기", "취소"):
            return
        import monitor
        try:
            skipped = [] if monitor.link() == "other" else monitor.connect()      # 따로 설치한 Usage Monitor가 있으면 그 연결을 쓴다
        except (OSError, ValueError, AttributeError) as e:
            inform(f"연결하지 못했어요. 설정 파일은 바꾸지 않았어요.\n\n{type(e).__name__}: {e}")
            return
        inform("연결했어요!\n\nClaude Code 세션을 새로 열고 질문을 한 번 보내면 사용량이 나와요.\n이미 열려 있던 세션은 잡히지 않아요."
               + "".join(f"\n\n참고: {x}" for x in skipped))
        self.settings["claude"] = True
        self.restart()

    def restart(self):
        self.save()
        update.launch(([sys.executable] if FROZEN else [Path(sys.executable).with_name("pythonw.exe"), HERE / "pet.py"]) + ["--home", self.settings_file.parent])
        self.leave_app()

    def leave_app(self):
        QApplication.quit()

    def contextMenuEvent(self, e):
        self.press = None
        self.build_menu().exec(e.globalPos())

    def choose(self, key, value):
        (w, h), foot = self.size_px(), self.y0 + self.size_px()[1]
        setattr(self, key, value)
        if key == "pet":
            self.jump_at = self.fountain_at = self.evolve_at = self.come_at = self.pounce_at = -99
        self.x, self.y0, self.target = self.x + (w - self.size_px()[0]) / 2, foot - self.size_px()[1], None
        if key == "roam":
            self.release()
        self.save()

    def toggle_autostart(self):
        try:
            autostart.turn(not autostart.read())
        except OSError:                        # 회사 정책으로 막힌 PC
            QMessageBox.warning(None, "바탕화면 동물", "이 PC에서는 자동 시작을 바꿀 수 없어요.")

    def welcome(self):
        """exe를 처음 실행했을 때 한 번만 자동 시작을 물어본다. 켜 둔 뒤 폴더를 옮겼으면 새 위치로 고친다."""
        try:
            if autostart.read() and autostart.read() != autostart.command():
                autostart.turn(True)
        except OSError:
            pass
        if self.settings.get("welcomed") or autostart.read():
            return
        box = QMessageBox(QMessageBox.Icon.Question, "바탕화면 동물", "로그인할 때마다 동물을 자동으로 띄울까요?\n\n"
                          "오른쪽 클릭 메뉴에서 언제든 바꿀 수 있어요.\n켜 두려면 이 폴더를 지우지 마세요.")
        box.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        yes = box.addButton("자동으로 띄우기", QMessageBox.ButtonRole.YesRole)
        box.addButton("아니요", QMessageBox.ButtonRole.NoRole)
        box.exec()
        self.settings["welcomed"] = True
        self.save()
        if box.clickedButton() is yes:
            self.toggle_autostart()

    def snooze(self):
        self.hidden_until = time.monotonic() + 3600
        self.check_visible()

    def save(self):
        if self.demo is None:
            self.settings_file.write_text(json.dumps({"pet": self.pet, "scale": self.scale, "roam": self.roam, "waves": self.waves,
                                                      "theme": self.theme, "colors": self.colors, "stage": self.fixed_stage, "minutes": round(self.minutes, 1), "alerts": self.reminders.data,
                                                      "welcomed": bool(self.settings.get("welcomed")), "anchor": self.anchor, "slept": self.slept, "note": self.settings.get("note"), "claude": self.settings.get("claude") is True},
                                                     ensure_ascii=False), "utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", choices=("work", "sleep"), help="설정을 저장하지 않고 이 모습으로 띄운다")
    ap.add_argument("--pet", choices=list(pets.PETS))
    ap.add_argument("--stage", type=int, choices=range(4))
    ap.add_argument("--home", type=Path, default=HERE, help="설정을 둘 폴더. 한 PC에 여러 마리를 띄워 볼 때")
    ap.add_argument("--relay", help="쪽지 전달소로 쓸 폴더. 없으면 인터넷 전달소")
    ap.add_argument("--finish", type=int, help=argparse.SUPPRESS)           # 업데이트 도우미: 이 번호의 앱이 꺼지면 --home의 파일을 바꾼다
    ap.add_argument("--updated", choices=("ok", "fail"), help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.finish is not None:
        update.finish(args.finish, args.home)
        return
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    lock = QLockFile(str(args.home / "pet.lock"))
    if not args.demo and not lock.tryLock(5000):
        return
    path, relay = args.home / "settings.json", Folder(args.relay) if args.relay else Web() if not args.demo else None
    if not args.demo and read_settings(path).get("claude") is True:
        sys.modules.setdefault("pet", sys.modules[__name__])        # claude_pet이 이 파일을 한 번 더 읽지 않게
        from claude_pet import ClaudePet
        pet = ClaudePet(path, relay)
    else:
        pet = Pet(args.demo, path, relay)
    if not args.demo:
        pet.updater = update.Updater(pet, HERE, FROZEN)
    if args.updated:
        pet.tell(f"새 버전 {update.VERSION}으로 바꿨어요!" if args.updated == "ok" else "업데이트하지 못했어요. 쓰던 버전 그대로예요")
        threading.Thread(target=update.clean, args=(HERE,), daemon=True).start()
    if args.demo:
        pet.pet = args.pet or pet.pet
        pet.fixed_stage = pet.fixed_stage if args.stage is None else args.stage
    pet.show()
    if FROZEN and not args.demo:
        QTimer.singleShot(800, pet.welcome)
    app.exec()
    if pet.post:
        pet.post.close()
    pet.save()


if __name__ == "__main__":
    main()
