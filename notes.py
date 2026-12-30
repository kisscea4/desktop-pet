"""쪽지 배달. 보내면 내 동물이 편지를 물고 화면 밖으로 나가고, 받는 사람 화면에는 그 동물이 뛰어 들어온다.

Link: 전달소와 주고받는 일(따로 도는 스레드). Courier: 편지를 나르는 동물 하나. Post: 이 펫의 우체국
"""
import math
import secrets
import threading
import time
import unicodedata
from datetime import datetime

from PySide6.QtCore import QObject, QPointF, QRect, QRectF, Qt, Signal, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPen, QPixmap, QPolygonF, QRegion
from PySide6.QtWidgets import QApplication, QButtonGroup, QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

import pets
import props
import sprite
from dialogs import RoomDialog
from relay import INVITE, NAME_MAX, TEXT_MAX, Web, pick

SPEED = 240                          # 배달할 때의 빠르기(px/초)
WAIT_SEC = None                      # 답장을 기다리며 나가 있는 시간(없으면 전달소가 정한 만큼). 지나면 돌아오고, 늦은 답장은 상대 동물이 가져온다
STAND_SEC = 60                       # 손님이 서서 기다리는 시간. 지나면 쪽지를 내 동물에게 맡기고 간다
QUICK = ("좋아!", "나중에")
WORDS = ("토끼", "고래", "펭귄", "도토리", "당근", "구름", "바다", "별빛")
ABC = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def new_code():
    """남이 맞히기 어려운 방 코드"""
    return secrets.choice(WORDS) + "-" + "".join(secrets.choice(ABC) for _ in range(8))


def clean(text, n):
    """받은 글에서 줄바꿈과 보이지 않는 글자를 뺀다."""
    return " ".join("".join(c if unicodedata.category(c)[0] != "C" or c == "\u200d" else " " for c in str(text)).split())[:n]


def look_of(raw):
    """받은 모습 정보가 이상하면 고쳐서 쓴다."""
    raw = raw if isinstance(raw, dict) else {}
    pet = raw.get("pet") if raw.get("pet") in pets.PETS else "rabbit"
    colors = sprite.THEMES if pet == "whale" else pets.COLORS[pet]
    stage = raw.get("stage")
    return {"pet": pet, "color": raw.get("color") if raw.get("color") in colors else next(iter(colors)), "stage": stage if stage in (0, 1, 2, 3) else 0}


class Link(QObject):
    """전달소에 주기적으로 들른다. 보낼 것이 생기면 바로 간다."""
    got, failed = Signal(dict), Signal(str)

    def __init__(self, relay, room, who, after=None):
        super().__init__()
        self.relay, self.room, self.who = relay, room, who         # who(): {"id", "name", "look"}
        self.out, self.lock, self.bell, self.stop = [], threading.Lock(), threading.Event(), False
        self.acks, self.seen, self.hurry, self.idle = [], set(), False, False         # hurry: 답장을 기다리는 중, idle: 자리를 비웠다
        self.after, self.bye = after, False                        # after: 먼저 끝나야 하는 지난번 스레드, bye: 끝날 때 나간다고 알린다
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def send(self, msg):
        with self.lock:
            self.out.append(msg)
        self.bell.set()

    def run(self):
        if self.after:
            self.after.join(40)
        while not self.stop:
            with self.lock:
                out, self.out = self.out, []
            try:
                acks = self.acks
                who = self.who()
                answer = dict(self.relay.post(self.room, dict(who, out=out, ack=acks)), name=who["name"])
                if answer["ok"]:
                    new = [m for m in answer["in"] if m["mid"] + m["kind"] not in self.seen]
                    self.acks = [m["mid"] + m["kind"] for m in answer["in"]]
                    self.seen.update(self.acks)
                    answer = dict(answer, **{"in": new})
            except Exception as e:           # 끊기면 보낼 것을 들고 있다가 다시 간다
                with self.lock:
                    self.out = out + self.out
                answer = None
                if not self.stop:
                    self.failed.emit(type(e).__name__)
            if answer and not self.stop:
                self.got.emit(answer)
            self.bell.wait(self.relay.every * (.3 if self.hurry else 3 if self.idle else 1) * (1 if answer else 2))
            self.bell.clear()
        if self.bye:
            try:
                self.relay.post(self.room, dict(self.who(), leave=True))
            except Exception:
                pass                         # 못 알려도 조금 뒤 꺼진 사람으로 보인다

    def close(self, leave=False):
        self.bye, self.stop = leave, True
        self.bell.set()


def letter(p, x, y, c, tilt):
    """동물이 문 편지. (x, y)는 가운데, c는 도트 한 칸"""
    u = c * .5
    p.save()
    p.translate(x, y)
    p.rotate(tilt)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(120, 80, 70), max(1, u)))
    p.setBrush(QColor(255, 252, 244))
    p.drawRect(QRectF(-8 * u, -5.5 * u, 16 * u, 11 * u))
    p.drawPolyline(QPolygonF([QPointF(-8 * u, -5 * u), QPointF(0, 1.5 * u), QPointF(8 * u, -5 * u)]))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(232, 84, 104))
    p.drawEllipse(QPointF(0, 1.5 * u), 2 * u, 2 * u)
    p.restore()


def dot(live):
    """메뉴의 접속 표시: 초록 점은 접속 중, 빈 회색 점은 꺼짐"""
    pix = QPixmap(32, 32)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen if live else QPen(QColor("#9aa0a6"), 3))
    p.setBrush(QColor("#22b455") if live else Qt.BrushStyle.NoBrush)
    p.drawEllipse(QRectF(7, 7, 18, 18))
    p.end()
    icon = QIcon(pix)
    icon.addPixmap(pix, QIcon.Mode.Disabled)   # 누를 수 없는 줄이어도 색을 그대로 둔다
    return icon


def courier_class():
    """pet.py가 이 파일을 부르므로 Pet은 나중에 가져온다."""
    import sys
    base = sys.modules.get("pet") if hasattr(sys.modules.get("pet"), "Pet") else sys.modules["__main__"]

    class Courier(base.Pet):
        """편지를 나르는 동물. goal까지 뛰어가고 arrived를 부른다."""

        def __init__(self, host, look, name):
            super().__init__("work")
            self.click.stop()
            self.host, self.name, self.area = host, name, host.screen()
            self.setWindowTitle("Desktop Pet Note")
            self.scale, self.pet, self.stage, self.fixed_stage = host.scale, look["pet"], look["stage"], look["stage"]
            self.anchor, self.slept, self.minutes = None, False, 0
            self.colors, self.theme = dict(self.colors), "blue"
            self.color = look["color"]
            self.goal, self.arrived, self.carry = None, None, True
            self.title, self.lines, self.buttons, self.pressed = "", [], [], None     # 말풍선과 그 안의 단추 [(글자, 할 일)]
            self.hits, self.waiting, self.box = [], False, QRect()
            self.typing = False                # 답장을 쓰는 동안은 입력 말풍선이 대신 뜬다
            self.y0 = self.floor(self.area)

        def screen(self):
            return self.area

        def goto(self, x, done):
            self.goal, self.arrived, self.waiting = x, done, False
            self.dir = 1 if x > self.x else -1

        def outside(self, side):
            """화면 밖 자리. side: -1 왼쪽, 1 오른쪽"""
            w = self.size_px()[0]
            return self.area.right() + 30 if side > 0 else self.area.left() - w - 30

        def say_note(self, title, text, buttons):
            self.title, self.lines, self.buttons, self.carry = title, base.wrap(text), buttons, False

        def hush(self):
            self.title, self.lines, self.buttons, self.hits = "", [], [], []

        def tick(self):
            now = time.monotonic()
            dt, self.last = min(.1, now - self.last), now
            self.action, self.scale = "work", self.host.scale
            if self.goal is not None:
                step = min(SPEED * dt, abs(self.goal - self.x))
                self.x += math.copysign(step, self.goal - self.x)
                self.gait, self.moved_at, self.look_end = 1, now, -99
                self.walked += step / self.scale if self.pet == "rabbit" else min(step / self.scale, 2)
                if abs(self.goal - self.x) < .5:
                    done, self.goal, self.arrived = self.arrived, None, None
                    self.walked, self.moved_at = 0, -99
                    if done:
                        done()
            else:
                self.gait, self.look_end = 0, now + 1
            self.place()
            self.setMask(QRegion(self.area.translated(-self.pos())))       # 옆 모니터에는 보이지 않게
            self.update()

        def check_visible(self):
            show = self.host.may_show()
            if show != self.isVisible():
                self.setVisible(show)

        def every_second(self):
            self.check_visible()

        def frame(self):
            if self.goal is None and self.lines:
                self.pat_at = -99
            return super().frame()

        def bubble_lines(self):
            return []

        def paintEvent(self, e):
            if self.waiting:                   # 나가고 없는 동안 집 자리에 남기는 표시
                p = QPainter(self)
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                p.setFont(QFont("Malgun Gothic", 9))
                text = "배달 중" + "." * (1 + int(time.monotonic() * 2) % 3)
                w, h = p.fontMetrics().horizontalAdvance("배달 중...") + 24, 24
                r = QRectF(base.WIN_W / 2 - w / 2, base.WIN_H / 2 + self.size_px()[1] / 2 - h - 4, w, h)
                p.setPen(QPen(QColor(150, 166, 196), 1))
                p.setBrush(QColor(255, 255, 255, 235))
                p.drawRoundedRect(r, 12, 12)
                p.setPen(QColor(62, 82, 120))
                p.drawText(QPointF(r.left() + 12, r.top() + 16), text)
                return
            super().paintEvent(e)

        def paint_more(self, p, left, top, w, h, occupied):
            c, mid = self.scale, left + w / 2
            if self.carry and self.goal is not None:
                dx, dy = MOUTH.get(self.pet, (.40, .56))
                tilt = 0
                if self.pet == "rabbit" and props.MOONER:
                    k = self.aloft()
                    tilt = -19 * math.cos(math.pi * k) * props.ramp(k, 0, .12) * (1 - .6 * props.ramp(k, .85, 1))
                a, ox, oy = math.radians(tilt), dx * w, (dy - .5) * h
                letter(p, mid + self.dir * (ox * math.cos(a) - oy * math.sin(a)), top + h / 2 + ox * math.sin(a) + oy * math.cos(a), c, self.dir * (tilt + 6))
            colors = sprite.THEMES[self.theme][1]
            style = props.bubble_style(self.pet, colors, self.color)
            font, bold, small = QFont("Malgun Gothic", 9), QFont("Malgun Gothic", 10, QFont.Weight.Bold), QFont("Malgun Gothic", 8)
            if not self.lines or self.typing:
                self.hits = []
                if self.name and not self.typing:                  # 누구의 동물인지 머리 위에 이름표를 단다
                    p.setFont(font)
                    n = p.fontMetrics().horizontalAdvance(self.name) + 16
                    r = QRectF(mid - n / 2, top - 22, n, 19)
                    p.setRenderHint(QPainter.RenderHint.Antialiasing)
                    p.setPen(QPen(QColor(*style[1]), 1))
                    p.setBrush(QColor(*style[0], 240))
                    p.drawRoundedRect(r, 9, 9)
                    p.setPen(QColor(*style[3]))
                    p.drawText(r, Qt.AlignmentFlag.AlignCenter, self.name)
                return
            fs, fb, fn = QFontMetrics(small), QFontMetrics(bold), QFontMetrics(font)
            sizes = [fn.horizontalAdvance(t) + 20 for t, _ in self.buttons]
            bw = max([fs.horizontalAdvance(self.title), sum(sizes) + 6 * (len(sizes) - 1)] + [fb.horizontalAdvance(x) for x in self.lines]) + 32
            bh = fs.height() + 4 + fb.height() * len(self.lines) + (32 if self.buttons else 4) + 14
            low, high = max(4, self.area.left() - self.pos().x() + 6), min(base.WIN_W, self.area.right() - self.pos().x()) - bw - 14
            bx, by = max(low, min(high, mid - bw / 2)), top - bh - 18
            self.box = QRect(round(bx), round(by), round(bw), round(bh))
            props.bubble(p, bx, by, bw, bh, max(bx + 16, min(bx + bw - 16, mid)), False, style)
            ink, y = QColor(*style[3]), by + 8
            p.setPen(ink)
            p.setFont(small)
            p.drawText(QPointF(bx + 14, y + fs.ascent()), self.title)
            y += fs.height() + 4
            p.setFont(bold)
            for line in self.lines:
                p.drawText(QPointF(bx + 14, y + fb.ascent()), line)
                y += fb.height()
            p.setFont(font)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            self.hits, x = [], bx + 14
            for i, ((text, act), n) in enumerate(zip(self.buttons, sizes)):
                r = QRectF(x, y + 5, n, 22)
                p.setPen(QPen(QColor(*style[1]), 1))
                p.setBrush(QColor(*style[1]) if self.pressed == i else QColor(*style[2]))
                p.drawRoundedRect(r, 7, 7)
                p.setPen(QColor(255, 255, 255) if self.pressed == i else ink)
                p.drawText(r, Qt.AlignmentFlag.AlignCenter, text)
                self.hits.append((r, act))
                x += n + 6

        # 단추만 눌린다. 나르는 동물은 끌거나 쓰다듬을 수 없다
        def mousePressEvent(self, e):
            self.pressed = next((i for i, (r, _) in enumerate(self.hits) if r.contains(e.position())), None) if e.button() == Qt.MouseButton.LeftButton else None

        def mouseMoveEvent(self, e):
            pass

        def mouseReleaseEvent(self, e):
            i, self.pressed = self.pressed, None
            if i is not None and i < len(self.hits) and self.hits[i][0].contains(e.position()):
                self.hits[i][1]()

        def mouseDoubleClickEvent(self, e):
            self.mousePressEvent(e)

        def contextMenuEvent(self, e):
            self.host.build_menu().exec(e.globalPos())

        def gone(self):
            self.timer.stop()
            self.guard.stop()
            self.hide()
            self.deleteLater()

    return Courier


MOUTH = {"whale": (.47, .64), "bee": (.42, .55), "monkey": (.30, .5)}         # 편지를 무는 자리(그림 폭·높이에 견준 값)


class Said(str):
    """내 동물이 받아 온 답장. 말풍선을 누르면 to(답할 쪽지)에게 이어서 답한다."""
    to = None


class WriteBubble(QDialog):
    """동물 머리 위 말풍선 안에서 바로 쓰는 쪽지와 답장. at()은 (말풍선 꼬리의 x, 동물 머리의 y, 화면)

    people: 받는 사람 단추 [(아이디, 보이는 이름)]. 답장이면 비우고 text에 받은 글을 넣는다.
    """
    PAD, TAIL = 14, 16

    def __init__(self, title, text, style, at, people=()):
        super().__init__(None, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle(title)
        self.look, self.at, self.tail = style, at, 0
        rgb = lambda c: "rgb(%d,%d,%d)" % tuple(c[:3])
        fill, edge, trim, ink, _ = style
        self.setStyleSheet(f"* {{font-family:'Malgun Gothic'; font-size:9pt; color:{rgb(ink)};}}"
                           f"QLineEdit {{background:white; border:1px solid {rgb(edge)}; border-radius:6px; padding:4px 6px;}}"
                           f"QPushButton {{background:{rgb(trim)}; border:1px solid {rgb(edge)}; border-radius:7px; padding:3px 10px;}}"
                           f"QPushButton:pressed, QPushButton:checked {{background:{rgb(edge)}; color:white;}} QPushButton:disabled {{background:transparent;}}")
        box, row = QVBoxLayout(self), QHBoxLayout()
        box.setContentsMargins(self.PAD + 4, self.PAD, self.PAD + 6, self.PAD + self.TAIL)
        box.setSpacing(6)
        for line, css in ((title, "font-size:8pt;"), (text, "font-size:10pt; font-weight:bold;")):
            if not line:
                continue
            label = QLabel(line)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            label.setStyleSheet(css)
            box.addWidget(label)
        self.to, grid = QButtonGroup(self), QGridLayout()
        grid.setSpacing(5)
        for i, (key, name) in enumerate(people):
            b = QPushButton(name.replace("&", "&&"))
            b.setCheckable(True)
            b.setAutoDefault(False)
            b.setProperty("to", key)
            b.clicked.connect(lambda: self.text.setFocus())
            self.to.addButton(b)
            grid.addWidget(b, i // 3, i % 3)
        if people:
            self.to.buttons()[0].setChecked(True)
            box.addLayout(grid)
        self.text = QLineEdit()
        self.text.setMaxLength(TEXT_MAX)
        self.text.setPlaceholderText("쓰고 Enter" if people else "답장 쓰고 Enter")
        self.text.setMinimumWidth(230)
        box.addWidget(self.text)
        self.ok, no = QPushButton("보내기"), QPushButton("닫기")
        self.ok.setEnabled(False)
        self.ok.setDefault(True)
        no.setAutoDefault(False)
        self.text.textChanged.connect(lambda s: self.ok.setEnabled(bool(s.strip())))
        self.ok.clicked.connect(self.accept)
        no.clicked.connect(self.reject)
        for b in (self.ok, no):
            row.addWidget(b)
        row.addStretch()
        box.addLayout(row)
        self.follow = QTimer(self, interval=40, timeout=self.place)

    def values(self):
        text, to = self.text.text().strip(), self.to.checkedButton()
        return (to.property("to"), text) if to else text

    def place(self):
        x, y, area = self.at()
        left = round(max(area.left() + 4, min(area.right() - self.width() - 4, x - self.width() / 2)))
        self.tail = x - left
        self.move(left, round(max(area.top() + 4, y - self.height())))
        self.update()

    def showEvent(self, e):
        super().showEvent(e)
        self.adjustSize()
        self.place()
        self.follow.start()
        self.raise_()
        self.activateWindow()
        self.text.setFocus()

    def hideEvent(self, e):
        self.follow.stop()
        super().hideEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        props.bubble(p, 6, 6, self.width() - 18, self.height() - 8 - self.TAIL, self.tail, False, self.look)


class Post(QObject):
    """이 펫의 우체국: 방에 들어가고, 보내고, 온 쪽지를 차례로 맞는다."""

    def __init__(self, pet, relay):
        super().__init__(pet)
        self.pet, self.relay, self.link, self.people, self.ready = pet, relay, None, [], False
        self.trip, self.queue, self.guest, self.Courier = None, [], None, None
        self.data = self.pet.settings.get("note") or {}
        if not isinstance(self.data, dict) or not self.data.get("id"):
            self.data = {"id": secrets.token_hex(8), "name": "", "room": ""}
        pet.settings["note"] = self.data
        self.down = 0                          # 잇달아 연결하지 못한 횟수
        self.last = None                       # 지난번 연결의 스레드
        self.renamed = None                    # 닉네임을 바꾸는 중이면 앞의 이름
        self.joining = False                   # 방금 들어가기를 눌렀는가
        self.look = self.my_look()
        if self.data["name"] and self.data["room"] and (not isinstance(relay, Web) or INVITE.match(self.data["room"])):
            self.join()

    # ── 방 ──
    def my_look(self):
        p = self.pet
        return {"pet": p.pet, "color": p.color, "stage": p.stage}

    def join(self):
        self.renamed = None
        self.people, self.ready, self.down = [], False, 0
        self.link = Link(self.relay, self.data["room"], lambda: {"id": self.data["id"], "name": self.data["name"], "look": self.look}, self.last)
        self.last = self.link.thread
        self.link.got.connect(self.got)
        self.link.failed.connect(self.failed)

    def leave(self):
        link, self.link = self.link, None
        self.people, self.ready, self.queue = [], False, []
        if link:
            link.got.disconnect()
            link.failed.disconnect()
            link.close(leave=True)

    def close(self):
        if self.link:
            self.link.close(leave=False)

    def ask_room(self, why=""):
        number = self.data.get("number") or (INVITE.match(self.data["room"]) or [None] * 3)[2]
        make = (lambda: f"{new_code()}@{number}") if number else None if isinstance(self.relay, Web) else new_code
        room = self.data["room"] or pick(QApplication.clipboard().text())     # 초대문을 복사해 두었으면 채워 준다. 이때 말고는 보지 않는다
        self.pet.ask(RoomDialog(self.data["name"], room, make, why, pick), self.enter)

    def invite(self):
        """초대문을 복사한다. 받은 사람은 이 글을 복사한 채 메뉴만 누르면 된다."""
        QApplication.clipboard().setText("바탕화면 동물 쪽지 방에 초대합니다.\n1. 이 메시지를 전체 복사하세요.\n2. 내 동물을 오른쪽 클릭하고 '쪽지 방에 들어가기'를 누르세요.\n"
                                         f"3. 닉네임만 쓰고 '들어가기'를 누르세요.\n\n초대 코드: {self.data['room']}\n")
        self.pet.tell("초대문을 복사했어요. 동료에게 붙여 넣어 보내세요")

    def enter(self, v):
        v = v[0], pick(v[1]) or v[1]
        if isinstance(self.relay, Web) and not INVITE.match(clean(v[1], 150)):
            self.data["name"] = clean(v[0], NAME_MAX)
            self.ask_room("초대 코드가 완전하지 않아요. 받은 메시지를 전부 복사해 붙여 넣어 주세요.")
            return
        if self.link and clean(v[1], 150) == self.data["room"]:      # 이름만 바꿀 때는 방에 그대로 있는다
            name = clean(v[0], NAME_MAX)
            if name != self.data["name"]:
                self.renamed = self.renamed or self.data["name"]     # 이미 있는 이름이면 되돌린다
                self.data["name"] = name
                self.link.bell.set()
            return
        self.leave()
        self.data["name"], self.data["room"] = clean(v[0], NAME_MAX), clean(v[1], 150)
        self.joining = True
        self.join()

    def quit_room(self):
        self.leave()
        found = INVITE.match(self.data["room"])
        if found:
            self.data["number"] = found[2]     # 다음에 새 방을 만들 때 쓴다
        self.data["room"] = ""
        self.pet.save()

    def failed(self, _):
        self.down += 1

    def got(self, answer):
        if self.sender() is not self.link and self.sender() is not None:
            return
        self.down = 0
        if not answer["ok"] and answer["why"] == "name" and self.renamed:
            self.data["name"], self.renamed = self.renamed, None
            self.link.bell.set()
            self.ask_room("이미 있는 닉네임이에요. 다른 이름을 써 주세요.")
            return
        if not answer["ok"]:
            self.leave()
            self.ask_room("이미 있는 닉네임이에요. 다른 이름을 써 주세요." if answer["why"] == "name" else "방이 가득 찼어요 (10명까지).")
            return
        if self.renamed and answer.get("name") == self.data["name"]:
            self.renamed = None
            self.pet.tell(f"닉네임을 {self.data['name']}(으)로 바꿨어요")
        self.look = self.my_look()
        on = {p["id"]: p["name"] for p in self.people if p["on"]}
        for p in answer["people"]:
            p["name"], p["pet"] = clean(p["name"], NAME_MAX), look_of(p["look"])["pet"]
            if self.ready and p["on"] and p["id"] not in on and p["id"] not in {q["id"] for q in self.people} and not self.quiet():
                self.pet.tell(f"{p['name']}님이 들어왔어요")
        if self.joining:
            n = sum(p["on"] for p in answer["people"])
            self.pet.tell("방에 들어왔어요! " + (f"지금 {n}명이 더 있어요" if n else "아직 아무도 없어요"))
        self.joining, self.people, self.ready = False, answer["people"], True
        for m in answer["in"]:
            self.take(m)
        self.next()

    def quiet(self):
        return self.pet.reminders.is_quiet(datetime.now())

    # ── 메뉴 ──
    def label(self, p):
        return f"{p['name']} ({pets.PETS[p['pet']][0]})"

    def menu(self, m):
        safe = lambda s: s.replace("&", "&&")
        if not self.link:
            m.addAction("쪽지 방에 들어가기…", self.ask_room)
            m.addSeparator()
            return
        on = [p for p in self.people if p["on"]]
        a = m.addAction("쪽지 배달 중…" if self.trip else "쪽지 보내기…" if on else "쪽지 보내기 (지금 아무도 없어요)", self.ask_send)
        a.setEnabled(bool(on) and not self.trip and self.guest is None)
        sub = m.addMenu(safe(f"쪽지 방 ({'연결이 끊겼어요' if self.down >= 3 else f'{len(on) + 1}명'})"))
        for text, live in [(f"{self.data['name']} (나)", True)] + [(self.label(p) + ("" if p["on"] else " - 꺼짐"), p["on"]) for p in sorted(self.people, key=lambda p: not p["on"])]:
            sub.addAction(dot(live), safe(text)).setEnabled(False)
        sub.addSeparator()
        sub.addAction("초대하기 (초대문 복사)", self.invite)
        sub.addAction("닉네임·방 바꾸기…", self.ask_room)
        sub.addAction("방에서 나가기", self.quit_room)
        m.addSeparator()

    # ── 보내기 ──
    def ask_send(self):
        on = [p for p in self.people if p["on"]]
        if on:
            pet, one = self.pet, len(on) == 1
            people = [(p["id"], p["name"]) for p in on] + ([] if one else [("*", f"모두 ({len(on)}명)")])
            d = self.bubble("누구에게 보낼까요?", "", pet, people)
            self.hold(d)
            pet.ask(d, lambda v: self.send(*v))

    def send(self, to, text):
        text = clean(text, TEXT_MAX)
        if not text or not self.link or self.trip:
            return
        ids = [p["id"] for p in self.people if p["on"]] if to == "*" else [to]
        if not ids:
            return
        names = {p["id"]: p["name"] for p in self.people}
        sent = {secrets.token_hex(6): i for i in ids}
        self.trip = {"sent": sent, "names": names, "replies": [], "missed": [], "out": False, "end": time.monotonic() + (WAIT_SEC or self.relay.wait), "text": text}
        for mid, i in sent.items():
            self.link.send({"mid": mid, "to": i, "kind": "note", "text": text})
        self.set_off()

    def make(self, look, name):
        self.Courier = self.Courier or courier_class()
        return self.Courier(self.pet, look, name)

    def set_off(self):
        """내 동물이 편지를 물고 가까운 화면 끝으로 나간다."""
        pet, c = self.pet, self.make(self.my_look(), "")
        w, area = pet.size_px()[0], pet.screen()
        side = -1 if pet.anchor and pet.peeking() and pet.anchor[0] == "left" else 1 if pet.anchor and pet.peeking() else -1 if pet.x + w / 2 < area.center().x() else 1
        c.x = max(area.left() - w / 2, min(area.right() - w / 2, pet.x))
        c.y0 = pet.y0
        self.trip.update(courier=c, home=c.x, side=side)
        pet.jump_at = pet.fountain_at = pet.come_at = -99
        pet.away = True
        c.check_visible()
        c.goto(c.outside(side), self.left)
        c.tick()
        pet.hide()

    def left(self):
        t = self.trip
        t["out"], t["at"] = True, t["courier"].x
        t["courier"].x, t["courier"].waiting = t["home"], True
        t["end"] = time.monotonic() + (WAIT_SEC or self.relay.wait)
        self.check_trip()

    def check_trip(self):
        """모두 답했거나 기다릴 만큼 기다렸으면 돌아온다."""
        t = self.trip
        if not t or not t["out"] or t.get("back"):
            return
        if len(t["replies"]) + len(t["missed"]) >= len(t["sent"]) or time.monotonic() > t["end"]:
            t["back"], c = True, t["courier"]
            c.x, c.carry = t["at"], bool(t["replies"] or t["missed"])
            c.goto(t["home"], self.home)

    def home(self):
        t, self.trip = self.trip, None
        pet = self.pet
        t["courier"].gone()
        pet.away, pet.last = False, time.monotonic()
        pet.check_visible()
        if len(t["sent"]) == 1 and t["replies"]:
            m = t["replies"][0]
            said = Said(f"{m['name']}: {m['text']}")
            said.to = m
            pet.tell(said, True)
            self.next()
            return
        said = [f"{m['name']}: {m['text']}" for m in t["replies"]]
        if t["missed"]:
            said.append(f"{', '.join(t['missed'])}님은 지금 없어요")
        if said:
            pet.tell("\n".join(said), True)
        else:
            pet.tell("쪽지를 두고 왔어요. 답장이 오면 알려 줄게요")
        self.next()

    # ── 받기 ──
    def take(self, m):
        name, kind = clean(m.get("name", ""), NAME_MAX), m.get("kind")
        t = self.trip
        mine = t and not t.get("back")
        if kind == "missed":
            if mine and m["mid"] in t["sent"]:
                t["missed"].append(name or t["names"].get(t["sent"][m["mid"]], "상대"))
            else:
                self.pet.tell(f"{name or '상대'}님에게 쪽지를 전하지 못했어요")
        elif kind == "reply" and mine and m.get("re") in t["sent"]:
            t["replies"].append(dict(m, name=name or "상대", text=clean(m["text"], TEXT_MAX)))
        elif kind in ("note", "reply"):
            self.queue.append(dict(m, name=name or "누군가", text=clean(m["text"], TEXT_MAX), look=look_of(m.get("look"))))
        self.check_trip()

    def next(self):
        """기다리던 쪽지를 하나씩 맞는다. 조용히 하는 중이거나 화면이 가려졌으면 나중에 온다."""
        self.check_trip()
        if self.link:
            self.link.hurry, self.link.idle = bool(self.trip), self.pet.idle() > 600
        if self.guest:
            if self.guest["until"] and time.monotonic() > self.guest["until"] and not self.pet.dialog:
                m = self.guest["msg"]
                self.pet.tell(f"{m['name']}: {m['text']}", True)
                self.see_off()
            return
        pet = self.pet
        if self.queue and not self.trip and not pet.press and pet.fall is None and not pet.dialog and pet.isVisible() and not self.quiet():
            self.welcome(self.queue.pop(0))

    def spot(self, c):
        """손님이 설 자리와 들어올 쪽. 가까운 화면 끝에서 들어와 내 동물 옆에 선다."""
        pet, area, w = self.pet, self.pet.screen(), c.size_px()[0]
        pw = pet.size_px()[0]
        x = pet.x
        if pet.peeking():
            x = area.left() - pw / 2 if pet.anchor[0] == "left" else area.right() - pw / 2
        side = -1 if x + pw / 2 < area.center().x() else 1
        near = x - w - 6 if side < 0 else x + pw + 6
        if area.left() + 10 <= near <= area.right() - w - 10:
            return near, side
        side = -side
        return (x - w - 6 if side < 0 else x + pw + 6), side

    def welcome(self, m):
        c = self.make(m["look"], m["name"])
        x, side = self.spot(c)
        c.x = c.outside(side)
        self.guest = {"msg": m, "courier": c, "side": side, "until": None}
        self.pet.hosting = True
        c.check_visible()
        c.goto(x, self.show_note)

    def show_note(self):
        g = self.guest
        m, c = g["msg"], g["courier"]
        g["until"] = time.monotonic() + STAND_SEC
        c.dir = 1 if self.pet.x > c.x else -1
        if m["kind"] == "reply":
            c.say_note(f"{m['name']}님의 답장", m["text"], [("답장…", self.ask_answer), ("확인", self.see_off)])
        else:
            c.say_note(f"{m['name']}님이 보낸 쪽지", m["text"], [(q, lambda q=q: self.answer(q)) for q in QUICK] + [("답장…", self.ask_answer), ("확인", self.see_off)])

    def reply(self, m, text):
        """쪽지나 답장 m에 답한다. 보냈으면 True"""
        text = clean(text, TEXT_MAX)
        if not self.link or not text:
            return False
        self.link.send({"mid": secrets.token_hex(6), "to": m["from"], "kind": "reply", "re": m["mid"], "text": text})
        self.pet.pat_at = time.monotonic()
        self.pet.hello = "답장 보냈어요!"
        return True

    def answer(self, text):
        if self.guest and self.reply(self.guest["msg"], text):
            self.see_off(True)

    def ask_answer(self):
        g = self.guest
        if g:
            c = g["courier"]
            c.typing = True
            d = self.write(g["msg"], c, self.answer)
            d.finished.connect(lambda _: setattr(c, "typing", False))

    def write(self, m, who, done):
        """who(동물) 머리 위에 답장 말풍선을 띄운다."""
        d = self.bubble(f"{m['name']}님에게 답장", m["text"], who)
        self.pet.ask(d, done)
        return d

    def bubble(self, title, text, who, people=()):
        style = props.bubble_style(who.pet, sprite.THEMES[who.theme][1], who.color)
        return WriteBubble(title, text, style, lambda: (who.x + who.size_px()[0] / 2, who.y0 - 2, who.screen()), people)

    def hold(self, d):
        """말풍선에 쓰는 동안 내 동물은 제자리에 있는다."""
        self.pet.hosting = True
        d.finished.connect(lambda _: setattr(self.pet, "hosting", self.guest is not None))

    def answer_said(self, said):
        """내 동물이 받아 온 답장에 이어서 답한다."""
        self.hold(self.write(said.to, self.pet, lambda text: self.reply(said.to, text)))

    def see_off(self, carry=False):
        g = self.guest
        if g and not g.get("leaving"):
            g["leaving"], g["until"] = True, None
            c = g["courier"]
            c.hush()
            c.carry = carry
            c.goto(c.outside(g["side"]), self.bye)

    def bye(self):
        self.guest["courier"].gone()
        self.guest, self.pet.hosting = None, False
        self.next()
