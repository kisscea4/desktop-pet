import unittest
from state import decide, finished, five_hour, pending, speed, stage


def snap(pct=21, verdict="safe", *items):
    return {"limits": {"5h": {"pct": pct, "verdict": verdict}},
            "live": {"items": [dict({"state_ts": 1000, "seen": False, "stale": False}, **i) for i in items]}}


class T(unittest.TestCase):
    def a(self, s, now=1005):
        return decide(s, now)[0]

    def test_actions(self):
        self.assertEqual(self.a(None), "offline")
        self.assertEqual(self.a(snap()), "sleep")
        self.assertEqual(self.a(snap(21, "safe", {"state": "working"})), "work")
        self.assertEqual(self.a(snap(21, "safe", {"state": "working"}, {"state": "decision"})), "ask")
        self.assertEqual(self.a(snap(21, "safe", {"state": "waiting", "seen": True})), "ask")
        self.assertEqual(self.a(snap(21, "safe", {"state": "decision", "seen": True})), "sleep")
        self.assertEqual(self.a(snap(100, "exhausted", {"state": "working"})), "full")
        self.assertEqual(self.a(snap(21, "safe", {"state": "working", "stale": True})), "sleep")

    def test_done_expires(self):
        s = snap(21, "safe", {"state": "done"})
        self.assertEqual(self.a(s), "done")
        self.assertEqual(self.a(s, 1100), "sleep")

    def test_reset_is_not_full(self):
        s = snap(100, "reset")
        self.assertIsNone(five_hour(s))
        self.assertEqual(self.a(s), "sleep")

    def test_speed(self):
        self.assertTrue(speed(None) == speed(10) > speed(50) > speed(90))

    def test_finished(self):
        self.assertEqual(finished(snap(21, "safe", {"state": "decision", "seen": True}), 1005)["state"], "decision")
        self.assertIsNotNone(finished(snap(21, "safe", {"state": "done", "seen": True}), 1005))
        self.assertIsNone(finished(snap(21, "safe", {"state": "done"}), 1100))
        self.assertIsNone(finished(snap(21, "safe", {"state": "working"}, {"state": "waiting"}), 1005))
        self.assertIsNone(finished(None, 1005))

    def test_pending(self):
        self.assertEqual(pending(snap(21, "safe", {"state": "done"}), 1600)["state"], "done")
        self.assertIsNone(pending(snap(21, "safe", {"state": "done", "seen": True}), 1005))
        self.assertIsNone(pending(snap(21, "safe", {"state": "working"}), 1005))
        self.assertIsNone(pending(snap(21, "safe", {"state": "done"}), 1000 + 7200))
        self.assertIsNone(pending(None, 1005))

    def test_stage(self):
        got = [stage(snap(p)) for p in (0, 29, 30, 49, 50, 89, 90, 100)]
        self.assertEqual(got, [0, 0, 1, 1, 2, 2, 3, 3])
        self.assertIsNone(stage(None))
        self.assertEqual(stage(snap(95, "reset")), 0)


if __name__ == "__main__":
    unittest.main()
