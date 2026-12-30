"""한 프로세스에서 펫 세 마리를 화면 없이 돌려 쪽지를 주고받는다."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pet as petmod
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

import notes
from relay import Folder, Web

app = QApplication.instance() or QApplication(sys.argv[:1])
petmod.fullscreen_app, petmod.remote_app = (lambda own: False), (lambda: False)
petmod.FlashWatch = lambda f: None
SHOTS = os.environ.get("SHOTS")
FAKE = os.environ.get("FAKE")         # 가짜 전달소 주소. 있으면 인터넷 방식으로 시험한다
ROOM = f"토끼-T{os.getpid():07d}@AKfycbTESTtestTESTtestTEST" if FAKE else "토끼-TEST2345"
Web.every = 1


def until(check, sec=15):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        app.processEvents()
        if check():
            return True
        time.sleep(.004)
    return False


def snap(w, name):
    if SHOTS:
        w.grab().save(f"{SHOTS}/{name}.png")


class NotesTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.pets = {}
        notes.SPEED, notes.WAIT_SEC, notes.STAND_SEC = 900, 5, 60
        for name, kind, x in (("하나", "rabbit", 60), ("두리", "cat", 560), ("세찌", "penguin", 300)):
            self.add(name, kind, x)
        self.assertTrue(until(lambda: all(sum(q["on"] for q in p.post.people) == 2 for p in self.pets.values())))
        for p in self.pets.values():
            p.alerts, p.alert_at = [], None

    def add(self, name, kind, x, room=ROOM):
        f = Path(self.dir.name) / f"{name}.json"
        f.write_text(json.dumps({"pet": kind, "note": {"id": "id-" + {"하나": "a", "두리": "b", "세찌": "c"}.get(name, "d"), "name": name, "room": room}, "anchor": ["pin", x + 60, 700], "welcomed": True}), "utf-8")
        p = petmod.Pet(None, f, Web(FAKE + "/{}") if FAKE else Folder(Path(self.dir.name) / "relay"))
        p.nap_at = time.monotonic() + 999
        p.show()
        self.pets[name] = p
        return p

    def tearDown(self):
        for p in self.pets.values():
            p.post.close()
            p.timer.stop(), p.guard.stop()
            for g in (p.post.guest, p.post.trip):
                if g:
                    g["courier"].gone()
            p.hide()
        until(lambda: False, .1)
        self.dir.cleanup()

    def press(self, who, word):
        """손님 말풍선의 단추를 진짜 마우스 이벤트로 누른다."""
        c = self.pets[who].post.guest["courier"]
        c.grab()
        at = next(r.center() for (r, _), (t, _) in zip(c.hits, c.buttons) if t == word)
        for kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
            app.sendEvent(c, QMouseEvent(kind, at, QPointF(c.mapToGlobal(at.toPoint())), Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))

    def standing(self, who):
        g = self.pets[who].post.guest
        return bool(g and g["courier"].lines)

    def text(self, who):
        return [a[0] for a in self.pets[who].alerts]

    def test_send_and_reply(self):
        a, b, c = self.pets["하나"], self.pets["두리"], self.pets["세찌"]
        a.post.send("id-b", "커피 마시러 갈래?")
        self.assertFalse(a.isVisible())
        until(lambda: False, .08)
        snap(a.post.trip["courier"], "1-leave")
        self.assertTrue(until(lambda: a.post.trip["courier"].waiting))
        snap(a.post.trip["courier"], "2-wait")
        self.assertTrue(until(lambda: b.post.guest and b.post.guest["courier"].area.left() < b.post.guest["courier"].x < b.post.guest["courier"].area.right() - 100))
        snap(b.post.guest["courier"], "3-arrive")
        self.assertTrue(until(lambda: self.standing("두리")))
        g = b.post.guest["courier"]
        until(lambda: False, .15)
        snap(g, "4-note")
        self.assertEqual((g.pet, g.title, " ".join(g.lines)), ("rabbit", "하나님이 보낸 쪽지", "커피 마시러 갈래?"))
        self.assertIsNone(c.post.guest)                      # 다른 사람에게는 가지 않는다
        self.press("두리", "좋아!")
        self.assertTrue(until(lambda: a.isVisible() and a.alerts))
        self.assertEqual(self.text("하나"), ["두리: 좋아!"])
        until(lambda: a.alert_at is not None)
        snap(a, "5-reply")
        self.assertTrue(until(lambda: b.post.guest is None))
        self.assertFalse(b.hosting)
        a.grab()                                             # 받아 온 답장의 말풍선을 눌러 이어서 답한다
        at = QPointF(a.bubble_rect.center())
        for kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
            app.sendEvent(a, QMouseEvent(kind, at, QPointF(a.mapToGlobal(at.toPoint())), Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
        self.assertTrue(a.hosting)
        until(lambda: False, .2)
        snap(a.dialog, "10-type-home")
        a.dialog.text.setText("1층에서 봐")
        a.dialog.accept()
        self.assertFalse(a.hosting)
        self.assertTrue(until(lambda: self.standing("두리")))
        self.assertEqual(b.post.guest["courier"].lines, ["1층에서 봐"])
        self.press("두리", "답장…")
        b.dialog.reject()                                    # 쓰다 닫으면 손님 말풍선이 다시 보인다
        self.assertFalse(b.post.guest["courier"].typing)
        self.press("두리", "확인")

    def test_everyone(self):
        a = self.pets["하나"]
        a.post.ask_send()
        until(lambda: False, .2)
        d = a.dialog
        snap(d, "11-send")
        self.assertEqual(sorted(b.text() for b in d.to.buttons()), ["두리", "모두 (2명)", "세찌"])
        self.assertTrue(a.hosting)
        self.assertFalse(d.ok.isEnabled())
        d.to.buttons()[-1].click()
        d.text.setText("점심 뭐 먹을까요?")
        d.ok.click()
        self.assertFalse(a.hosting)
        self.assertTrue(until(lambda: self.standing("두리") and self.standing("세찌")))
        self.press("두리", "좋아!")
        self.press("세찌", "나중에")
        self.assertTrue(until(lambda: a.alerts))
        self.assertEqual(sorted(self.text("하나")[0].split("\n")), ["두리: 좋아!", "세찌: 나중에"])
        until(lambda: a.alert_at is not None)
        snap(a, "6-all")

    def test_late_reply_comes_by_their_pet(self):
        a, b = self.pets["하나"], self.pets["두리"]
        a.post.send("id-b", "회의 가자")
        self.assertTrue(until(lambda: self.standing("두리")))
        self.assertTrue(until(lambda: a.post.trip is None, 20))
        self.assertIn("두고 왔어요", self.text("하나")[0])
        b.post.answer("이제 봤어요")
        self.assertTrue(until(lambda: self.standing("하나")))
        g = a.post.guest["courier"]
        snap(g, "7-late")
        self.assertEqual((g.pet, g.title, g.lines), ("cat", "두리님의 답장", ["이제 봤어요"]))
        b.alerts = []
        self.assertTrue(until(lambda: b.post.guest is None))
        self.press("하나", "답장…")                 # 답장에도 이어서 답할 수 있다
        until(lambda: False, .2)
        snap(a.dialog, "9-type")
        self.assertEqual(a.dialog.values(), "")
        a.dialog.text.setText("좋아 지금 가")
        a.dialog.ok.click()
        self.assertTrue(until(lambda: self.standing("두리")))
        self.assertEqual(b.post.guest["courier"].lines, ["좋아 지금 가"])
        self.press("두리", "확인")
        self.assertTrue(until(lambda: a.post.guest is None and b.post.guest is None))

    def test_two_at_once_take_turns(self):
        b = self.pets["두리"]
        self.pets["하나"].post.send("id-b", "첫째")
        self.pets["세찌"].post.send("id-b", "둘째")
        seen = []
        for _ in range(2):
            self.assertTrue(until(lambda: self.standing("두리")))
            seen.append(b.post.guest["msg"]["text"])
            self.press("두리", "나중에")
            self.assertTrue(until(lambda: not self.standing("두리")))
        self.assertEqual(set(seen), {"첫째", "둘째"})

    def test_turned_off(self):
        a, b = self.pets["하나"], self.pets["두리"]
        b.post.close()
        a.post.send("id-b", "있어?")
        self.assertTrue(until(lambda: a.post.trip["courier"].waiting))
        a.post.take({"mid": next(iter(a.post.trip["sent"])), "kind": "missed", "name": "두리"})
        self.assertTrue(until(lambda: a.alerts))
        self.assertEqual(self.text("하나"), ["두리님은 지금 없어요"])

    def test_quiet_waits(self):
        a, b = self.pets["하나"], self.pets["두리"]
        b.quiet(1)
        a.post.send("id-b", "나중에 봐도 돼")
        until(lambda: b.post.queue, 6)
        until(lambda: False, 1.5)
        self.assertIsNone(b.post.guest)
        b.quiet(off=True)
        self.assertTrue(until(lambda: self.standing("두리")))

    def test_nobody_answers(self):
        b = self.pets["두리"]
        self.pets["하나"].post.send("id-b", "자리 비움")
        self.assertTrue(until(lambda: self.standing("두리")))
        b.post.guest["until"] = time.monotonic() - 1
        self.assertTrue(until(lambda: b.post.guest is None))
        self.assertEqual(self.text("두리"), ["하나: 자리 비움"])

    def test_strange_input(self):
        b = self.pets["두리"]
        b.post.take({"mid": "x", "kind": "note", "from": "id-a", "name": "이상\n한<b>이름이아주길어요", "text": "줄\n바꿈\x00" + "가" * 300, "look": {"pet": "용", "stage": 99, "color": 3}})
        self.assertTrue(until(lambda: self.standing("두리")))
        until(lambda: False, .15)
        snap(b.post.guest["courier"], "8-long")
        self.assertGreater(b.post.guest["courier"].box.top(), 0)       # 긴 쪽지도 창 안에 다 들어간다
        g = b.post.guest
        self.assertLessEqual(len(g["msg"]["text"]), 60)
        self.assertNotIn("\n", g["msg"]["name"])

    def test_same_name_and_join(self):
        d = self.add("두리2", "bee", 200)
        d.post.leave()
        self.assertTrue(until(lambda: all(p["id"] != "id-d" for p in self.pets["하나"].post.people)))
        d.post.enter(("두리", ROOM))
        self.assertTrue(until(lambda: d.dialog is not None))      # 이미 있는 이름이면 다시 묻는다
        d.dialog.close()
        d.post.enter(("넷째", ROOM))
        self.assertTrue(until(lambda: "넷째님이 들어왔어요" in self.text("하나")))
        self.assertTrue(until(lambda: any("3명" in x for x in self.text("두리2"))))

    def test_rename_stays_in_room(self):
        a, b = self.pets["하나"], self.pets["두리"]
        link, seen = a.post.link, []
        a.post.enter(("새이름", ROOM))
        look = lambda: (seen.append([p["on"] for p in b.post.people if p["id"] == "id-a"]), any(p["name"] == "새이름" for p in b.post.people))[1]
        self.assertTrue(until(look))
        self.assertTrue(all(x == [True] for x in seen))      # 바꾸는 동안에도 상대 목록에서 사라지지 않는다
        self.assertIs(a.post.link, link)
        self.assertTrue(until(lambda: any("바꿨어요" in x for x in self.text("하나"))))
        self.assertEqual(self.text("두리"), [])
        a.post.enter(("두리", ROOM))                          # 이미 있는 이름
        self.assertTrue(until(lambda: a.dialog is not None))
        self.assertEqual(a.post.data["name"], "새이름")
        a.dialog.close()
        a.post.send("id-b", "아직 방에 있어")
        self.assertTrue(until(lambda: self.standing("두리")))

    def test_menu_every_pet(self):
        import pets
        a = self.pets["하나"]
        a.build_menu()
        for k in pets.PETS:
            c = a.post.make(notes.look_of({"pet": k, "stage": 0}), "이름")
            c.x, c.y0, c.carry = 300, 500, True
            c.goto(600, None)
            for _ in range(9):
                c.last -= .03
                c.tick()
            snap(c, f"pet-{k}")
            c.gone()


if __name__ == "__main__":
    unittest.main()
