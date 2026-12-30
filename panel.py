"""고래를 클릭하면 뜨는 사용량 창. 기본은 간결하게, '자세히'를 누르면 전부 보인다. 내용과 문구는 usage_monitor 위젯(web/app.js)과 같은 규칙을 쓴다."""
import re
import time
import winreg

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QCursor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

W, PAD = 270, 12
SW, SP, TAIL = 226, 20, 8          # 간결한 화면의 폭·여백, 말풍선 꼬리 높이
C = {k: QColor(v) for k, v in dict(
    surface="#1a1a19", t1="#e8e7e1", t2="#c3c2b7", t3="#898781", track="#2c2c2a", base="#383835",
    good="#0ca30c", warning="#fab219", critical="#d03b3b", idle="#5f5e5a", input="#3987e5", output="#d95926",
    cache_read="#199e70", cache_creation="#c98500", working="#3987e5", waiting="#f08c1a", decision="#a370f0",
    done="#0ca30c", error="#d03b3b").items()}
DARK = {k: C[k].name() for k in ("surface", "t1", "t2", "t3", "track", "base")} | {"alert": "#fab219"}
LIGHT = dict(surface="#ffffff", t1="#23222b", t2="#55545e", t3="#74737d", track="#ececf1", base="#dedee4", alert="#a85400")


def use_windows_theme():
    """Windows 앱 색 모드(밝게/어둡게)를 따른다."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            light = winreg.QueryValueEx(k, "AppsUseLightTheme")[0]
    except OSError:
        light = 1
    set_palette(bool(light))


def set_palette(light):
    C.update({k: QColor(v) for k, v in (LIGHT if light else DARK).items()})


STATE = {"working": "작업 중", "waiting": "승인·응답 대기", "decision": "결정 필요", "done": "완료", "error": "오류"}
HEALTH = {"live": ("실시간", "good"), "recent": ("30분 내", "warning"), "idle": ("유휴", "idle"),
          "missing": ("수집 끊김 의심", "critical")}
SOURCE = {"otel": "OTel", "appmeta": "앱 정보"}


def clock(ts):
    t, n = time.localtime(ts), time.localtime()
    return time.strftime("%H:%M" if t[:3] == n[:3] else "%m-%d %H:%M", t)


def span(sec):
    sec = max(0, round(sec))
    d, h, m = sec // 86400, sec % 86400 // 3600, sec % 3600 // 60
    return f"{d}일 {h}시간" if d else f"{h}시간 {m}분" if h else f"{m}분"


def compact(n):
    for unit, name in ((1e6, "M"), (1e3, "K")):
        if n >= unit:
            v = n / unit
            return (f"{v:.0f}" if v >= 10 else f"{v:.1f}".removesuffix(".0")) + name
    return f"{n:g}"


def model_name(m):
    if not m or not m.startswith("claude-"):
        return m or "—"
    base, _, suffix = m[7:].partition("[")
    family, *ver = re.sub(r"-\d{8}$", "", base).split("-")
    return f"{family.capitalize()} {'.'.join(ver)}{' [' + suffix if suffix else ''}".strip()


def eta(lim):
    v = lim["verdict"]
    if v == "exhaust_before_reset":
        return f"{clock(lim['eta_ts'])} 소진 예상", True
    return {"no_usage": ("사용 없음", False), "safe": ("리셋 전 소진 안 함", False), "exhausted": ("한도 도달", True),
            "reset": ("리셋됨 · 새 관측 대기", False)}.get(v, ("속도 산출 불가", False))


def method(lim):
    if lim["verdict"] == "reset":
        return f"리셋 전 마지막 값 {lim['pct']}%"
    if not lim["method"] or lim["rate_pct_per_hour"] is None:
        return ""
    return f"{'추세' if lim['method'] == 'trend' else '창 평균'} · 시간당 {lim['rate_pct_per_hour']:.1f}%p"


def nice_max(v):
    if v <= 0:
        return 1
    e = 10 ** (len(str(int(v))) - 1)
    return next(m * e for m in (1, 2, 4, 6, 8, 10) if m * e >= v)


def title_of(i):
    return i.get("title") or next((p for p in reversed(re.split(r"[\\/]", i.get("cwd") or "")) if p), i["session_id"][:8])


def visible_sessions(items):
    """위젯과 같이 5개까지. 완료가 아닌 세션이 더 많으면 모두."""
    return items[:max(5, sum(i["state"] != "done" for i in items))]


class Panel(QWidget):
    def __init__(self, on_session, hint):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Tool | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("Desktop Pet Panel")
        self.setMouseTracking(True)
        self.on_session, self.hint, self.snap, self.stage_text = on_session, hint, None, ""
        self.rows, self.hot, self.detail = [], None, False
        self.toggle_rect, self.tail_x, self.accent = QRectF(), None, QColor("#5b9be6")
        self.resize(W, 60)

    def set_data(self, snap, stage_text, accent):
        self.snap, self.stage_text, self.accent = snap, stage_text, accent
        if self.detail:
            self.resize(W, self.height_for(snap) + TAIL)
        else:
            self.resize(SW, self.simple_height(snap) + TAIL)
        self.update()

    def showEvent(self, _):
        use_windows_theme()

    @staticmethod
    def simple_sessions(s):
        """간결한 화면에는 내가 봐야 할 세션만: 대기·결정·오류, 아직 확인하지 않은 최근 완료. 최대 2개"""
        now = time.time()
        return [i for i in s["live"]["items"] if not i["stale"] and (
            i["state"] == "waiting" or i["state"] in ("decision", "error") and not i["seen"]
            or i["state"] == "done" and not i["seen"] and now - i["state_ts"] < 7200)][:2]

    def simple_height(self, s):
        if not s:
            return 74
        n = len(self.simple_sessions(s))
        return 14 + 62 * 2 + (n * 28 + 8 if n else 0) + 42

    @staticmethod
    def height_for(s):
        if not s:
            return 74
        n = len(visible_sessions(s["live"]["items"]))
        more = len(s["live"]["items"]) > n
        health = sum(not (h["source"] == "appmeta" and h["status"] == "live") for h in s["health"])
        return 66 * 2 + 154 + 66 + health * 16 + (n + more) * 22 + (10 if n else 0) + 66

    def leaveEvent(self, _):
        self.hot = None
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def row_at(self, pos):
        return next((i for r, i in self.rows if r.contains(pos)), None)

    def mouseMoveEvent(self, e):
        self.hot = self.row_at(e.position())
        self.setCursor(Qt.CursorShape.PointingHandCursor if self.hot or self.toggle_rect.contains(e.position()) else Qt.CursorShape.ArrowCursor)
        self.update()

    def mouseReleaseEvent(self, e):
        if self.toggle_rect.contains(e.position()):
            self.detail = not self.detail
            self.update()
            return
        item = self.row_at(e.position())
        if item and e.button() == Qt.MouseButton.LeftButton:
            self.on_session(item)

    # ── 그리기 ──
    def text(self, x, y, s, size=11, color="t1", bold=False, right=False, width=None):
        """y는 글자 기준선. right면 x가 오른쪽 끝. 그린 폭을 돌려준다."""
        f = QFont("Malgun Gothic")
        f.setPixelSize(size)
        f.setBold(bold)
        fm = QFontMetrics(f)
        if width:
            s = fm.elidedText(s, Qt.TextElideMode.ElideRight, int(width))
        w = fm.horizontalAdvance(s)
        self.p.setFont(f)
        self.p.setPen(C[color])
        self.p.drawText(QPointF(x - w if right else x, y), s)
        return w

    def fill(self, x, y, w, h, color, r=0):
        self.p.setPen(Qt.PenStyle.NoPen)
        self.p.setBrush(C[color])
        self.p.drawRoundedRect(QRectF(x, y, w, h), r, r)

    def paintEvent(self, _):
        self.p = p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.bubble()
        self.rows = []
        if not self.snap:
            title, more = self.hint()
            self.text(SP, 31, title, 12, "t1", True)
            self.text(SP, 52, more, 11, "t2")
        elif not self.detail:
            self.simple(self.snap)
        else:
            y = self.limit(PAD - 2, "5시간", self.snap["limits"].get("5h"))
            y = self.limit(y, "7일", self.snap["limits"].get("7d"))
            y = self.burn(y, self.snap["burn"])
            y = self.side(y, self.snap)
            self.live(y, self.snap["live"]["items"])
            self.footer()
        if self.snap:
            self.toggle_button()
        p.end()

    def bubble(self):
        """둥근 카드. 고래가 바로 아래 있으면 꼬리를 단다."""
        path = QPainterPath()
        path.addRoundedRect(QRectF(.5, .5, self.width() - 1, self.height() - TAIL - 1), 14, 14)
        if self.tail_x is not None:
            x, y = max(24, min(self.width() - 24, self.tail_x)), self.height() - TAIL - 1.5
            tail = QPainterPath(QPointF(x - 8, y))
            tail.lineTo(x, y + TAIL)
            tail.lineTo(x + 8, y)
            tail.closeSubpath()
            path = path.united(tail)
        self.p.setPen(QPen(C["base"], 1))
        self.p.setBrush(C["surface"])
        self.p.drawPath(path)

    def footer(self):
        """진화 단계 한 줄. 버튼은 toggle_button이 그린다."""
        self.text(PAD, self.height() - TAIL - 48, self.stage_text, 11, "t3")

    def toggle_button(self):
        """아래쪽 전체 폭 버튼. 두 화면에서 같은 자리에 있어 같은 곳을 눌러 펼치고 줄인다."""
        w, y = self.width(), self.height() - TAIL - 38
        self.toggle_rect = rect = QRectF(10, y, w - 20, 28)
        over = rect.contains(QPointF(self.mapFromGlobal(QCursor.pos())))
        self.fill(rect.x(), y, rect.width(), 28, "base" if over else "track", 8)
        label = "간단히 보기" if self.detail else "자세히 보기"
        f = QFont("Malgun Gothic")
        f.setPixelSize(12)
        x = (w - QFontMetrics(f).horizontalAdvance(label) - 16) / 2
        x += self.text(x, y + 18, label, 12, "t1") + 11
        d = -1 if self.detail else 1
        self.p.setPen(QPen(C["t2"], 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        self.p.drawPolyline([QPointF(x - 4, y + 14 - 2 * d), QPointF(x, y + 14 + 2 * d), QPointF(x + 4, y + 14 - 2 * d)])

    def simple(self, s):
        x, right, y = SP, SW - SP, 14
        for label, key in (("5시간", "5h"), ("7일", "7d")):
            lim = s["limits"].get(key)
            known = lim and lim["verdict"] != "reset"
            pct = min(100, lim["pct"]) if known else 0
            self.text(x, y + 18, label, 13, "t2")
            self.text(right, y + 19, f"{lim['pct']}%" if known else "—", 19, bold=True, right=True)
            self.fill(x, y + 27, right - x, 8, "track", 4)
            if pct:
                C["accent"] = C["critical"] if pct >= 90 else C["warning"] if pct >= 70 else self.accent
                self.fill(x, y + 27, max(8, (right - x) * pct / 100), 8, "accent", 4)
            note, color = "확인 전", "t3"
            if known:
                note = f"{span(lim['resets_at'] - time.time())} 뒤 초기화"
                if lim["verdict"] == "exhaust_before_reset":
                    note, color = f"{clock(lim['eta_ts'])}쯤 다 쓸 것 같아요", "alert"
                elif lim["verdict"] == "exhausted":
                    note, color = f"다 썼어요 · {note}", "alert"
            self.text(x, y + 50, note, 11, color)
            y += 62
        shown = self.simple_sessions(s)
        if shown:
            y += 4
        for i in shown:
            rect = QRectF(10, y, SW - 20, 26)
            self.rows.append((rect, i))
            if self.hot and self.hot["session_id"] == i["session_id"]:
                self.fill(10, y, SW - 20, 26, "track", 8)
            self.fill(x, y + 10, 7, 7, i["state"], 3.5)
            w = self.text(right, y + 17, {"waiting": "승인 대기"}.get(i["state"], STATE[i["state"]]), 11, "t3", right=True)
            self.text(x + 14, y + 17, title_of(i), 12, "t1", width=right - x - w - 24)
            y += 28

    def limit(self, y, label, lim):
        right = W - PAD
        self.text(PAD, y + 11, label, 11, "t2")
        if not lim:
            self.text(PAD, y + 40, "관측 없음", 12, "t3")
            return y + 66
        gone = lim["verdict"] == "reset"
        if not gone:
            self.text(right, y + 11, f"리셋 {clock(lim['resets_at'])} · {span(lim['resets_at'] - time.time())} 남음",
                      11, "t3", right=True)
        w = self.text(PAD, y + 41, "—" if gone else str(lim["pct"]), 27, bold=True)
        if not gone:
            self.text(PAD + w + 1, y + 41, "%", 13, "t2")
        main, alert = eta(lim)
        x = PAD + 74
        if alert:
            self.fill(x, y + 21, 7, 7, "critical")
        self.text(x + (12 if alert else 0), y + 29, main, 12, bold=True)
        self.text(x, y + 43, method(lim), 11, "t3")
        self.fill(PAD, y + 50, W - PAD * 2, 5, "track", 2.5)
        pct = 0 if gone else min(100, lim["pct"])
        if pct:
            self.fill(PAD, y + 50, max(5, (W - PAD * 2) * pct / 100), 5,
                      "critical" if pct >= 90 else "warning" if pct >= 70 else "good", 2.5)
        return y + 66

    def burn(self, y, burn):
        series = burn["series"]
        self.text(PAD, y + 11, "최근 60분 토큰", 11, "t2")
        self.text(W - PAD, y + 11, f"합계 {compact(sum(map(sum, series.values())))}", 11, "t3", right=True)
        x = PAD
        for key, name in (("cache_read", "캐시 읽기"), ("cache_creation", "캐시 쓰기"), ("input", "입력"), ("output", "출력")):
            self.fill(x, y + 20, 7, 7, key, 1)
            x += 11 + self.text(x + 11, y + 28, name, 10, "t2") + 10
        self.chart(y + 36, 50, series, ("cache_read", "cache_creation"))
        self.chart(y + 90, 34, series, ("input", "output"))
        plot = W - PAD * 2 - 30
        for i in (0, 15, 30, 45):
            self.text(PAD + plot * i / 60, y + 138, clock(burn["start_ts"] + i * 60), 10, "t3")
        self.text(PAD + plot, y + 138, clock(burn["start_ts"] + (burn["minutes"] - 1) * 60), 10, "t3", right=True)
        return y + 154

    def chart(self, y, h, series, keys):
        plot, n = W - PAD * 2 - 30, len(series[keys[0]])
        top = nice_max(max(sum(series[k][i] for k in keys) for i in range(n)))
        for frac in (.5, 1):
            gy = y + h - h * frac
            self.fill(PAD, gy, plot, 1, "track")
            self.text(W - PAD, gy + 4, compact(top * frac), 10, "t3", right=True)
        self.fill(PAD, y + h, plot, 1, "base")
        slot = plot / n
        for i in range(n):
            base = y + h
            for k in keys:
                bh = series[k][i] / top * h
                if bh > 0:
                    self.fill(PAD + i * slot + slot * .15, base - bh, slot * .7, bh, k)
                    base -= bh

    def side(self, y, s):
        cur, last = (s["sessions"] or [{}])[0], s.get("last_request") or {}
        src = cur if cur.get("model") else last
        w = self.text(PAD, y + 12, model_name(src.get("model")), 13, bold=True)
        if src.get("effort"):
            self.text(PAD + w + 8, y + 12, f"effort {src['effort']}", 11, "t3")
        ctx, cache = cur.get("ctx_pct"), cur.get("cache_hit")
        cells = (("컨텍스트", "—" if ctx is None else f"{ctx:.0f}%"), ("캐시", "—" if cache is None else f"{cache * 100:.0f}%"),
                 ("오늘", f"${s['today']['cost_micros_est'] / 1e6:.2f}"), ("요청", str(s["today"]["requests"])))
        for i, (label, value) in enumerate(cells):
            x, yy = PAD + i % 2 * 125, y + 31 + i // 2 * 18
            w = self.text(x, yy, label, 11, "t3")
            self.text(x + w + 6, yy, value, 12, bold=True)
        y += 66
        for h in s["health"]:
            if h["source"] == "appmeta" and h["status"] == "live":
                continue
            label, color = HEALTH.get(h["status"], (h["status"], "idle"))
            self.fill(PAD, y - 1, 7, 7, color, 3.5)
            self.text(PAD + 12, y + 6, f"{SOURCE.get(h['source'], h['source'])} · {label} · {clock(h['last_seen'])}", 11, "t3")
            y += 16
        return y

    def live(self, y, items):
        if not items:
            return
        self.fill(PAD, y, W - PAD * 2, 1, "base")
        y += 6
        shown = visible_sessions(items)
        for i in shown:
            rect = QRectF(4, y, W - 8, 22)
            self.rows.append((rect, i))
            if self.hot and self.hot["session_id"] == i["session_id"]:
                self.fill(4, y, W - 8, 22, "track", 4)
            new, color = not i["seen"], "idle" if i["stale"] else i["state"]
            if new:
                self.fill(5, y + 3, 3, 16, color, 1.5)
            self.fill(PAD + 2, y + 8, 7, 7, color, 3.5)
            age = self.text(W - PAD, y + 15, span(time.time() - i["state_ts"]), 11, "t3", right=True)
            status = STATE[i["state"]] + (f" · {i['detail']}" if i.get("detail") else "")
            self.text(PAD + 15, y + 15, title_of(i), 11, "t1" if new else "t2", bold=new, width=104)
            self.text(PAD + 125, y + 15, status, 11, "t2" if new else "t3", width=W - PAD * 2 - 125 - age - 8)
            y += 22
        if len(items) > len(shown):
            self.text(PAD + 15, y + 15, f"외 {len(items) - len(shown)}개", 11, "t3")
