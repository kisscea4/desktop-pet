import hashlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import update


def zipped(names):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n in names:
            z.writestr(n, "새 " + n)
    return b.getvalue()


class Reply(io.BytesIO):
    headers = {}


GOOD = ("desktop-pet/desktop-pet.exe", "desktop-pet/_internal/a.dll", "desktop-pet/um-hook.exe")


class T(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.home = Path(d.name)
        (self.home / "_internal").mkdir()
        for n in ("desktop-pet.exe", "_internal/a.dll", "_internal/old.dll", "settings.json"):
            (self.home / n).write_text("옛", "utf-8")

    def reply(self, body):
        p = mock.patch.object(update, "_open", lambda url: Reply(body))
        p.start()
        self.addCleanup(p.stop)

    def release(self, tag, **kw):
        a = {"name": "desktop-pet-windows.zip", "digest": "sha256:" + "a" * 64, "browser_download_url": update.FILES + "v9/desktop-pet-windows.zip", **kw}
        self.reply(json.dumps({"tag_name": tag, "assets": [a]}).encode())

    def get(self, body, sha=None):
        self.reply(body)
        return update.fetch({"url": "x", "sha": sha or hashlib.sha256(body).hexdigest()}, self.home)

    def test_check(self):
        self.release("v99.0.0")
        self.assertEqual(update.check()["version"], "99.0.0")
        for tag in ("v" + update.VERSION, "v1.0.9", "엉터리"):
            self.release(tag)
            self.assertIsNone(update.check())
        self.assertGreater(update.number("v1.10.0"), update.number("1.9.9"))

    def test_check_refuses(self):
        for bad in ({"digest": None}, {"digest": "md5:1"}, {"browser_download_url": "https://evil.example/desktop-pet-windows.zip"}, {"name": "x.zip"}):
            self.release("v99.0.0", **bad)
            with self.assertRaises(ValueError):
                update.check()

    def test_swap(self):
        exe = self.get(zipped(GOOD))
        self.assertTrue(exe.exists())
        self.assertTrue(update.swap(self.home))
        self.assertEqual((self.home / "_internal/a.dll").read_text("utf-8"), "새 desktop-pet/_internal/a.dll")
        self.assertFalse((self.home / "_internal/old.dll").exists())
        self.assertTrue((self.home / "um-hook.exe").exists())
        self.assertEqual((self.home / "settings.json").read_text("utf-8"), "옛")
        update.clean(self.home)
        self.assertFalse((self.home / "update").exists())

    def test_failed_swap_goes_back(self):
        self.get(zipped(GOOD))
        with open(self.home / "desktop-pet.exe"):                 # 누가 쥐고 있어서 옮길 수 없다
            self.assertFalse(update.swap(self.home, tries=2))
        self.assertEqual((self.home / "_internal/old.dll").read_text("utf-8"), "옛")
        self.assertEqual((self.home / "desktop-pet.exe").read_text("utf-8"), "옛")
        self.assertFalse((self.home / "um-hook.exe").exists())

    def test_refuses_bad_file(self):
        for body, sha in ((zipped(GOOD), "0" * 64), (zipped(GOOD + ("desktop-pet/../../x",)), None), (zipped(("other/desktop-pet.exe",)), None), (b"not a zip", None)):
            with self.assertRaises((ValueError, zipfile.BadZipFile)):
                self.get(body, sha)
            self.assertFalse((self.home / "update" / "new").exists())


if __name__ == "__main__":
    unittest.main()
