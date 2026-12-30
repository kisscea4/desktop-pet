import tempfile
import threading
import unittest

from relay import INVITE, Folder, Web, pick, sync

LOOK = {"pet": "rabbit"}


def go(room, who, now, out=(), **more):
    return sync(room, {"id": who, "name": more.pop("name", who.upper()), "look": LOOK, "out": list(out), **more}, now)


def note(to, text="안녕", mid="m1", kind="note", **more):
    return {"mid": mid, "to": to, "text": text, "kind": kind, **more}


class RelayTest(unittest.TestCase):
    def setUp(self):
        self.r = {}
        for who in "abc":
            go(self.r, who, 0)

    def test_only_the_receiver_gets_it_once(self):
        go(self.r, "a", 1, [note("b")])
        self.assertEqual(go(self.r, "c", 1)["in"], [])
        got = go(self.r, "b", 1)["in"]
        self.assertEqual([(m["text"], m["name"], m["kind"]) for m in got], [("안녕", "A", "note")])
        self.assertEqual(len(go(self.r, "b", 2)["in"]), 1)          # 답이 끊겼을 수 있으니 받았다고 할 때까지 다시 준다
        self.assertEqual(go(self.r, "b", 2, ack=["m1note"])["in"], [])
        self.assertNotIn("안녕", str(self.r))              # 가져간 쪽지는 남지 않는다

    def test_reply_goes_back(self):
        go(self.r, "b", 1, [note("a", "좋아!", "m2", "reply", re="m1")])
        self.assertEqual([(m["re"], m["text"]) for m in go(self.r, "a", 1)["in"]], [("m1", "좋아!")])

    def test_offline_and_unknown_come_back(self):
        go(self.r, "a", 30)
        self.assertEqual([m["kind"] for m in go(self.r, "a", 30, [note("b"), note("zzz", mid="m2")])["in"]], ["missed", "missed"])

    def test_not_picked_up_comes_back(self):
        go(self.r, "a", 1, [note("b")])
        self.assertEqual([(m["kind"], m["mid"], m["name"]) for m in go(self.r, "a", 25)["in"]], [("missed", "m1", "B")])
        self.assertEqual(go(self.r, "b", 25)["in"], [])

    def test_same_name(self):
        self.assertEqual(go(self.r, "d", 1, name="A"), {"ok": False, "why": "name"})
        self.assertTrue(go(self.r, "d", 60, name="A")["ok"])          # 꺼진 사람의 이름은 쓸 수 있다

    def test_full(self):
        for i in range(7):
            self.assertTrue(go(self.r, f"x{i}", 1)["ok"])
        self.assertEqual(go(self.r, "y", 1)["why"], "full")
        self.assertTrue(go(self.r, "a", 1)["ok"])

    def test_people_and_leave(self):
        self.assertEqual({(p["name"], p["on"]) for p in go(self.r, "a", 5)["people"]}, {("B", True), ("C", True)})
        go(self.r, "b", 6, leave=True)
        self.assertEqual({p["name"] for p in go(self.r, "a", 6)["people"]}, {"C"})

    def test_same_note_twice(self):
        go(self.r, "a", 1, [note("b")])
        go(self.r, "a", 1, [note("b")])
        self.assertEqual(len(go(self.r, "b", 1)["in"]), 1)

    def test_taken_is_not_missed(self):
        go(self.r, "a", 1, [note("b")])
        go(self.r, "b", 1)
        self.assertEqual(go(self.r, "a", 25)["in"], [])

    def test_lock(self):
        w = Web()
        box = w.lock("토끼-AAAA2222", "x", {"글": "커피 마시러 갈래?"})
        self.assertEqual(w.unlock("토끼-AAAA2222", "x", box), {"글": "커피 마시러 갈래?"})
        self.assertIsNone(w.unlock("토끼-AAAA2223", "x", box))       # 다른 방
        self.assertIsNone(w.unlock("토끼-AAAA2222", "y", box))       # 다른 곳에 갖다 붙인 것
        self.assertIsNone(w.unlock("토끼-AAAA2222", "x", box[:60] + ("A" if box[60] != "A" else "B") + box[61:]))
        self.assertIsNone(w.unlock("토끼-AAAA2222", "x", "엉터리"))
        self.assertNotEqual(box, w.lock("토끼-AAAA2222", "x", {"글": "커피 마시러 갈래?"}))
        self.assertLess(len(w.lock("토끼-AAAA2222", "x", "가" * 60)), 700)

    def test_invite(self):
        self.assertTrue(INVITE.match("토끼-AAAA2222@" + "AKfycb_x-" * 6))
        for bad in ("토끼-AAAA2222", "토끼-AAAA2222@https://evil.example/aaaaaaaaaaaaaaaa", "토끼-AAAA2222@a/../b" + "c" * 20):
            self.assertIsNone(INVITE.match(bad))

    def test_pick(self):
        code = "펭귄-AAAA2222@" + "AKfycb_x-" * 6
        for text in (code, f"초대합니다.\n초대 코드: {code}\n", f"앞 {code} 뒤", f"({code})"):
            self.assertEqual(pick(text), code)
        for text in ("", None, "안녕하세요", "펭귄-AAAA2222", "a@b.com"):
            self.assertEqual(pick(text), "")

    def test_long_text_is_cut(self):
        go(self.r, "a", 1, [note("b", "가" * 500)])
        self.assertEqual(len(go(self.r, "b", 1)["in"][0]["text"]), 60)

    def test_folder_many_at_once(self):
        with tempfile.TemporaryDirectory() as d:
            f, got = Folder(d), []
            req = lambda i, out=(): {"id": i, "name": i, "look": LOOK, "out": list(out)}
            f.post("방", req("z"))
            ts = [threading.Thread(target=lambda i=i: [f.post("방", req(f"p{i}", [note("z", f"{i}-{k}", f"{i}{k}")])) for k in range(5)]) for i in range(5)]
            [t.start() for t in ts]
            [t.join() for t in ts]
            got = f.post("방", req("z"))["in"]
            self.assertEqual(len({m["text"] for m in got}), 25)


if __name__ == "__main__":
    unittest.main()
