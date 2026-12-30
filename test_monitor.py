import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import monitor
from usage_monitor import connect as claude


class T(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.home = Path(d.name)
        env = {k: v for k, v in os.environ.items() if not k.startswith("USAGE_MONITOR")}
        for p in (mock.patch.dict(os.environ, {**env, "USERPROFILE": d.name, "HOME": d.name}, clear=True),
                  mock.patch.object(claude, "FROZEN", True),
                  mock.patch.object(claude.sys, "executable", str(self.home / "앱 폴더" / "desktop-pet.exe"))):
            p.start()
            self.addCleanup(p.stop)
        self.settings = self.home / ".claude" / "settings.json"

    def write(self, data):
        self.settings.parent.mkdir(exist_ok=True)
        self.settings.write_text(data if isinstance(data, str) else json.dumps(data), "utf-8")

    def test_connect_and_back(self):
        mine = {"model": "opus", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo hi"}]}]}}
        self.write(mine)
        self.assertEqual(monitor.link(), "none")
        self.assertEqual(monitor.connect(), [])
        self.assertEqual(monitor.link(), "ours")
        self.assertEqual(len(list((self.home / ".claude/usage-monitor/backup").iterdir())), 1)
        monitor.disconnect()
        self.assertEqual(json.loads(self.settings.read_text("utf-8")), mine)

    def test_keeps_other_statusline(self):
        self.write({"statusLine": {"type": "command", "command": "mine"}})
        self.assertEqual(len(monitor.connect()), 1)
        self.assertEqual(json.loads(self.settings.read_text("utf-8"))["statusLine"]["command"], "mine")

    def test_broken_settings_untouched(self):
        self.write("{ broken")
        with self.assertRaises(ValueError):
            monitor.connect()
        self.assertEqual(self.settings.read_text("utf-8"), "{ broken")

    def test_moved_folder(self):
        monitor.connect()
        with mock.patch.object(claude.sys, "executable", str(self.home / "새 위치" / "desktop-pet.exe")):
            self.assertEqual(monitor.link(), "other")
            monitor.repair()
            self.assertEqual(monitor.link(), "ours")
            self.assertNotIn("앱 폴더", self.settings.read_text("utf-8"))

    def test_other_install_untouched(self):
        cmd = 'C:/py/python.exe -S "C:/u/.claude/usage-monitor/hooks/usage_stop_guard.py"'
        self.write({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": cmd}]}]}})
        before = self.settings.read_bytes()
        monitor.repair()
        self.assertEqual((monitor.link(), self.settings.read_bytes()), ("other", before))

    def test_session(self):
        self.assertEqual(monitor.session_url("local_ab-1"), "claude://code/continue?session=local_ab-1")
        for bad in (None, "", "local_a&b", "x"):
            self.assertEqual(monitor.session_url(bad), "claude://")


if __name__ == "__main__":
    unittest.main()
