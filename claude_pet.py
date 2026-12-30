"""Claude 사용량을 보여 주는 동물. 메뉴에서 "Claude 사용량 연결"을 고른 사람에게만 pet.py가 이 모습으로 띄운다.

사용량은 함께 넣은 usage_monitor가 이 PC에서 모은다(monitor.py).
클릭: 확인하지 않은 세션이 있으면 그 세션으로 이동, 없으면 사용량 창 열고 닫기(바깥을 눌러도 닫힘) / 말풍선·세션 줄 클릭: 그 세션 열기
"""
import ctypes
import json
import os
import threading
import time

from pet import Pet, QColor, QCursor, QPainter, QPen, QPointF, QRectF, Qt

import claude_window
import monitor
import state
from dialogs import confirm, inform
from panel import Panel


class Feed(threading.Thread):
    """2초마다 스냅샷을 읽는다."""

    def __init__(self):
        super().__init__(daemon=True)
        self.snap = self.url = None

    def seen(self, session_id):
        """위젯에서 세션 줄을 눌렀을 때처럼 '확인함'으로 표시한다. 실패해도 넘어간다."""
        import urllib.parse
        import urllib.request

        def post():
            try:
                url = self.url.replace("/api/snapshot", f"/api/sessions/{urllib.parse.quote(session_id, safe='')}/seen")
                urllib.request.urlopen(urllib.request.Request(url, method="POST"), timeout=3).close()
            except OSError:
                pass
        if self.url:
            threading.Thread(target=post, daemon=True).start()

    def run(self):
        import urllib.request
        while True:
            monitor.keep_receiving(self.snap)
            try:
                self.url = monitor.snapshot_url()
                with urllib.request.urlopen(self.url, timeout=3) as r:
                    self.snap = json.load(r)
            except (OSError, ValueError):
                self.snap = None
            time.sleep(2)


class ClaudePet(Pet):
    AUTO_STAGE = "자동 (30·50·90%에 진화)"

    def __init__(self, settings, relay=None):
        self.feed = Feed()
        self.feed.start()
        self.panel, self.pinned = Panel(self.open_session, monitor.hint), False
        self.fountain_seen, self.fountain_session = None, None
        self.was_down = False
        self.opened = None                     # 방금 연 세션. 모니터에 "확인함"이 반영되기 전에 또 열지 않게
        super().__init__(None, settings, relay)
        self.setWindowTitle("Desktop Pet (Claude)")

    def think(self, wall):
        return state.decide(self.feed.snap, wall)

    def auto_stage(self):
        return state.stage(self.feed.snap)

    def pct(self):
        return state.five_hour(self.feed.snap)

    def pace(self):
        return state.speed(self.pct())

    def work_rate(self):
        return 4 if (self.pct() or 0) >= 90 else 7

    def breath(self):
        return max(0, 100 - (self.pct() or 0)) / 100

    def busy(self):
        return self.panel.isVisible()

    def close_popup(self):
        self.pinned = False

    def on_tick(self, now, wall):
        self.update_panel(now)
        self.close_on_outside_click()

    def auto_trick(self, now):
        self.perform(now)                      # 뿌리기는 답변이 끝났다는 신호라서 자동 재주에 섞지 않는다

    def update_effects(self, now, wall):
        """답변이 끝나면 물을 뿜고, 헤엄치는 동안 가끔 파도를 타고 점프한다."""
        hit = state.finished(self.feed.snap, wall)
        key = hit and (hit["session_id"], hit["state_ts"])
        if key and key != self.fountain_seen:
            # 완료 직후 '결정 필요'로 바뀌는 같은 답변은 한 번만 뿜는다
            if key[0] != self.fountain_session or now - self.fountain_at > 12:
                self.fountain_at, self.fountain_session = now, key[0]
            self.fountain_seen = key
        super().update_effects(now, wall)

    def update_panel(self, now):
        """클릭해서 연 동안 사용량 창을 고래 옆 빈자리에 둔다."""
        show = self.isVisible() and self.pinned and not self.dragging
        if show:
            nxt = next((x for x in state.STAGE_PCT if (self.pct() or 0) < x), None)
            text = self.stage_names()[self.stage]
            if self.fixed_stage is None:
                text += f" · {nxt}%에 진화" if nxt else " · 최종 진화"
            self.panel.set_data(self.feed.snap, text, QColor(*self.body_rgb()))
            area, (w, h) = self.screen(), self.size_px()
            pw, ph = self.panel.width(), self.panel.height()
            px = max(area.left() + 4, min(area.right() - pw - 4, self.x + w / 2 - pw / 2))
            py, tail = self.y0 - ph - 2, self.x + w / 2 - px
            if py < area.top():                # 위에 자리가 없으면 아래, 그것도 없으면 옆
                py, tail = self.y0 + h + 8, None
                if py + ph > area.bottom():
                    px = self.x - pw - 8 if self.x - pw - 8 >= area.left() else self.x + w + 8
                    py = max(area.top() + 4, min(area.bottom() - ph - 4, self.y0))
            self.panel.tail_x = tail
            self.panel.move(round(px), round(py))
        if show != self.panel.isVisible():
            self.panel.setVisible(show)

    def close_on_outside_click(self):
        """창 밖을 누르면 닫는다. 이 창들은 포커스를 받지 않으므로 버튼 상태를 직접 본다."""
        down = bool(ctypes.windll.user32.GetAsyncKeyState(1) & 0x8000)
        if down and not self.was_down and self.panel.isVisible():
            pos = QCursor.pos()
            w, h = self.size_px()
            on_whale = QRectF(self.x, self.y0 - 16, w, h + 32).contains(pos)
            if not on_whale and not self.panel.geometry().contains(pos):
                self.pinned = False
        self.was_down = down

    def evolve_note(self):
        return [] if self.pct() is None else [f"5시간 한도 {100 - self.pct()}% 남음"]

    def bubble_text(self):
        title = (self.item or {}).get("title") or ""
        title = title[:16] + "…" if len(title) > 17 else title
        text = {"ask": ["확인이 필요해요!"], "done": ["다 했어요!"], "error": ["앗, 오류가 났어요"],
                "full": ["한도를 다 썼어요…", self.reset_text("5h")]}.get(self.action, [])
        if text and title:
            text = text + [title]
            if self.action in ("ask", "done", "error") and self.pending():
                text.append("누르면 이동해요")
        return text

    def limit(self, window):
        return ((self.feed.snap or {}).get("limits") or {}).get(window) or {}

    def reset_text(self, window):
        left = self.limit(window).get("resets_at", 0) - time.time()
        if left <= 0:
            return ""
        h, m = int(left // 3600), int(left % 3600 // 60)
        return (f"{h // 24}일 {h % 24}시간" if h >= 24 else f"{h}시간 {m}분" if h else f"{m}분") + " 뒤 초기화"

    def paint_more(self, p, left, top, w, h, occupied):
        hit = None if occupied or self.panel.isVisible() else self.pending()
        if hit:                                # 말풍선이 사라진 뒤에도 확인할 때까지 남는 표시
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            cx, cy = left + w * (.86 if self.dir > 0 else .14), top + h * .12
            p.setPen(QPen(QColor(255, 255, 255), 2))
            p.setBrush(QColor("#0a8f2f" if hit["state"] == "done" else "#c2410c"))
            p.drawEllipse(QRectF(cx - 8, cy - 8, 16, 16))
            if hit["state"] == "done":
                p.drawPolyline([QPointF(cx - 3.5, cy), QPointF(cx - 1, cy + 3), QPointF(cx + 4, cy - 3)])
            else:
                p.drawLine(QPointF(cx, cy - 4), QPointF(cx, cy + 1))
                p.drawPoint(QPointF(cx, cy + 4))

    def click_bubble(self, pos):
        if self.item and self.bubble_rect.contains(pos):
            self.open_session(self.item)
            return True
        return False

    def pending(self):
        hit = state.pending(self.feed.snap, time.time())
        return None if hit and (hit["session_id"], hit["state_ts"]) == self.opened else hit

    def clicked(self):
        """확인하지 않은 세션이 있으면 그리로 가고, 없으면 사용량 창을 연다."""
        hit = self.pending()
        if hit:
            self.open_session(hit)
        else:
            self.open_panel()

    def open_panel(self):
        self.pinned = True
        self.panel.detail = False              # 새로 열 때는 항상 간단한 화면부터

    def open_session(self, item):
        """확인함으로 표시하고 Claude 앱의 그 세션을 연다."""
        self.feed.seen(item["session_id"])
        self.opened = (item["session_id"], item["state_ts"])
        claude_window.restore()
        try:
            os.startfile(monitor.session_url(item.get("app_session_id")))
        except OSError:
            pass

    def menu_top(self, m):
        m.addAction("사용량 보기", self.open_panel)

    def claude_menu(self, m):
        if monitor.link() == "none":
            m.addAction("Claude와 다시 연결…", self.connect_claude)
        m.addAction("Claude 연결 끊기…", self.disconnect_claude)

    def disconnect_claude(self):
        """이 앱이 더한 것만 지우고 보통 동물로 다시 켠다. 따로 설치한 Usage Monitor의 연결은 그대로 둔다."""
        if not confirm("Claude 연결을 끊을까요?\n\nClaude Code 설정에서 이 앱이 더한 항목만 지워요.", "연결 끊기", "그대로 두기"):
            return
        try:
            if monitor.link() == "ours":
                monitor.disconnect()
        except (OSError, ValueError, AttributeError) as e:
            inform(f"연결을 끊지 못했어요.\n\n{type(e).__name__}: {e}")
            return
        self.settings["claude"] = False
        self.restart()

    def welcome(self):
        super().welcome()
        monitor.repair()
