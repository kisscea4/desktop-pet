"""Claude 사용량은 원하는 사람만: 연결 전에는 아무것도 건드리지 않고, 연결한 뒤에도 메모·쪽지·업데이트가 그대로 되는지 본다."""
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pet
from PySide6.QtWidgets import QApplication, QDialog

app = QApplication.instance() or QApplication([])


def spin(sec=.2):
    end = time.time() + sec
    while time.time() < end:
        app.processEvents()
        time.sleep(.01)


class T(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "settings.json"
        for p in (mock.patch.object(pet, "FROZEN", True), mock.patch.object(pet.update, "launch"), mock.patch.object(pet.Pet, "leave_app")):
            p.start()
            self.addCleanup(p.stop)

    def make(self, cls, **kw):
        p = cls(settings=self.path, relay=pet.Web(), **kw)
        p.updater = pet.update.Updater(p, self.path.parent, False)
        self.addCleanup(lambda: (p.timer.stop(), p.guard.stop(), p.updater.timer.stop(), p.hide(), p.deleteLater()))
        return p

    def texts(self, p):
        return [a.text() for a in p.build_menu().actions()]

    def test_not_loaded_unless_chosen(self):
        code = ("import os,sys;os.environ['QT_QPA_PLATFORM']='offscreen';import pet;from PySide6.QtWidgets import QApplication;a=QApplication([]);"
                "p=pet.Pet(None,pet.Path(sys.argv[1]),pet.Web());p.build_menu();"
                "print([m for m in ('monitor','claude_pet','usage_monitor','uvicorn') if m in sys.modules])")
        out = subprocess.run([sys.executable, "-c", code, str(self.path)], capture_output=True, text=True, cwd=Path(pet.__file__).parent)
        self.assertEqual(out.stdout.strip(), "[]", out.stderr)

    def test_plain_pet(self):
        p = self.make(pet.Pet)
        t = self.texts(p)
        self.assertIn("Claude 사용량 연결…", t)
        self.assertTrue(any("업데이트" in x for x in t) and any("쪽지" in x for x in t))
        self.assertNotIn("사용량 보기", t)

    def test_invite(self):
        code, clip = "펭귄-AAAA2222@" + "AKfycb_x-" * 6, QApplication.clipboard()
        self.addCleanup(clip.clear)
        host, guest = self.make(pet.Pet), self.make(pet.Pet)
        host.post.data["room"] = code
        host.post.invite()
        with mock.patch.object(guest.post, "join") as join:
            guest.post.ask_room()
            self.assertEqual(guest.dialog.room.text(), code)
            guest.dialog.room.setText("")
            guest.dialog.room.insert("")
            guest.dialog.room.paste()              # 직접 붙여 넣어도 코드만 남는다
            self.assertEqual(guest.dialog.room.text(), code)
            guest.dialog.name.setText("손님")
            guest.dialog.accept()
            join.assert_called_once()
        self.assertEqual(guest.post.data["room"], code)
        clip.setText("비밀 메모")
        other = self.make(pet.Pet)
        other.post.data["room"] = ""
        other.post.ask_room()
        self.assertEqual(other.dialog.room.text(), "")
        other.dialog.close()

    def test_connect(self):
        import monitor
        p = self.make(pet.Pet)
        with mock.patch.object(monitor, "link", return_value="none"), mock.patch.object(monitor, "connect", return_value=[]) as go, mock.patch.object(pet, "inform"):
            with mock.patch.object(pet, "confirm", return_value=False):
                p.connect_claude()
            go.assert_not_called()
            pet.update.launch.assert_not_called()
            with mock.patch.object(pet, "confirm", return_value=True):
                p.connect_claude()
            go.assert_called_once()
        pet.update.launch.assert_called_once()
        self.assertIs(pet.read_settings(self.path)["claude"], True)

    def test_claude_pet(self):
        import claude_pet
        import monitor
        with mock.patch.object(claude_pet.Feed, "start"), mock.patch.object(monitor, "link", return_value="ours"), mock.patch.object(monitor, "disconnect") as off:
            p = self.make(claude_pet.ClaudePet)
            p.settings["claude"] = True
            p.show()
            spin()
            t = self.texts(p)
            for x in ("사용량 보기", "Claude 연결 끊기…", "쪽지 방에 들어가기…"):
                self.assertIn(x, t)
            p.ask_note()                       # 1.6.0에서는 이 창이 열리지 않았다
            self.assertIsInstance(p.dialog, QDialog)
            p.dialog.close()
            p.tell("안녕", True)
            self.assertTrue(p.alerts)
            with mock.patch.object(claude_pet, "confirm", return_value=True):
                p.disconnect_claude()
            off.assert_called_once()
            self.assertIs(pet.read_settings(self.path)["claude"], False)

    def test_updater(self):
        p = self.make(pet.Pet)
        u = p.updater
        for answer, word in ((None, "가장 새"), (OSError("x"), "확인하지 못")):
            p.alerts = []
            with mock.patch.object(pet.update, "check", side_effect=[answer]):
                u.look(True)
                spin()
            self.assertIn(word, p.alerts[0][0])
        with mock.patch.object(pet.update, "check", return_value={"version": "9.0.0"}):
            u.look(False)                      # 하루 한 번 보는 것만으로는 바꾸지 않는다
            spin()
        self.assertIsNone(u.pct)
        pet.update.launch.assert_not_called()
        self.assertIn("업데이트 (새 버전 9.0.0 있어요)", self.texts(p))
        u.frozen = True
        u.new = None
        with mock.patch.object(pet.update, "check", return_value={"version": "9.0.0"}), mock.patch.object(pet.update, "fetch", return_value=Path("new.exe")):
            u.look(True)                       # 한 번 누르면 확인부터 바꾸기까지 이어진다
            spin(.4)
        self.assertEqual(pet.update.launch.call_args[0][0][1], "--finish")
        p.leave_app.assert_called_once()
        p.alerts = []
        with mock.patch.object(pet.update, "fetch", side_effect=ValueError("다름")):
            u.start()
            spin()
        self.assertIn("그대로", p.alerts[-1][0])


if __name__ == "__main__":
    unittest.main()
