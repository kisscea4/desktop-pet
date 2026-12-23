import json
import unittest
from datetime import datetime, timedelta

from reminders import Reminders

DAY = datetime(2026, 12, 23)       # 수요일


def run(r, start, end, step=1, **k):
    """start부터 end까지 step초마다 확인하며 나온 알림 [(시각, 문구, 남길까)]"""
    out, now = [], start
    while now <= end:
        out += [(f"{now:%H:%M}", *x) for x in r.check(now, **k)]
        now += timedelta(seconds=step)
    return out


def t(h, m=0, s=0, day=DAY):
    return day.replace(hour=h, minute=m, second=s)


class RemindersTest(unittest.TestCase):
    def test_hourly_once_and_only_in_work_hours(self):
        got = run(Reminders(), t(0), t(23, 59), 7)
        self.assertEqual([x[0] for x in got], [f"{h:02}:00" for h in range(9, 19)])
        self.assertEqual((got[0][1], got[3][1], got[4][1]), ("9시예요!", "정오예요!", "1시예요!"))

    def test_weekend_is_silent(self):
        r = Reminders({"lunch": True, "leave": True})
        self.assertEqual(run(r, t(8, day=datetime(2026, 12, 26)), t(20, day=datetime(2026, 12, 26)), 20), [])

    def test_hourly_off(self):
        self.assertEqual(run(Reminders({"hourly": False}), t(8), t(20), 20), [])

    def test_no_hourly_when_started_just_after_the_hour(self):
        self.assertEqual(run(Reminders(), t(10, 0, 1), t(10, 30), 1), [])

    def test_lunch_replaces_noon_and_leave_twice(self):
        r = Reminders({"lunch": True, "leave": True, "leave_at": "17:30"})
        self.assertEqual([x[1] for x in run(r, t(11, 59), t(12, 5))], ["점심시간이에요! 맛있게 드세요"])
        self.assertEqual([x[0] for x in run(r, t(17, 1), t(17, 40))], ["17:20", "17:30"])

    def test_leave_just_after_midnight(self):
        r = Reminders({"leave": True, "leave_at": "00:05"})
        self.assertEqual([x[0] for x in run(r, t(0), t(1))], ["00:05"])

    def test_timer_and_note_wait_until_visible(self):
        r = Reminders({"hourly": False})
        r.start_timer(t(10), 5)
        r.add_note(t(10), "10:10", "자료 보내기")
        self.assertEqual(run(r, t(10), t(10, 20), visible=False), [])
        got = run(r, t(10, 21), t(10, 22))
        self.assertEqual([(x[1], x[2]) for x in got], [("5분 타이머가 끝났어요!", True), ("10:10 자료 보내기", True)])
        self.assertEqual((r.data["timer"], r.data["notes"]), (None, []))

    def test_hourly_is_skipped_while_hidden(self):
        r = Reminders()
        run(r, t(9, 59), t(10, 2), visible=False)
        self.assertEqual(run(r, t(10, 2, 1), t(10, 30)), [])

    def test_quiet(self):
        r = Reminders()
        r.start_timer(t(9, 50), 5)
        r.quiet_for(t(9, 50), 1)
        got = run(r, t(9, 50), t(11, 1))
        self.assertEqual([x[0] for x in got], ["10:50", "11:00"])
        r.quiet_for(t(11, 2))
        self.assertTrue(r.is_quiet(t(23, 59)))
        self.assertFalse(r.is_quiet(t(0) + timedelta(days=1)))

    def test_past_note_goes_to_tomorrow(self):
        r = Reminders()
        self.assertEqual(r.add_note(t(15), "09:30", "x"), t(9, 30) + timedelta(days=1))
        self.assertEqual(r.add_note(t(15), "16:00", "y"), t(16))
        self.assertEqual([n["text"] for n in r.data["notes"]], ["y", "x"])

    def test_rest(self):
        on = {"hourly": False, "rest": True}
        self.assertEqual([x[0] for x in run(Reminders(on), t(9), t(10, 45))], ["09:50", "10:40"])
        r = Reminders(on)
        run(r, t(9), t(9, 40))
        run(r, t(9, 40), t(9, 46), idle=400)
        self.assertEqual([x[0] for x in run(r, t(9, 46), t(10, 40))], ["10:36"])
        r = Reminders(on)
        run(r, t(9), t(9, 40))
        self.assertEqual(run(r, t(11), t(11, 45)), [])         # 절전에서 깨어남

    def test_settings_round_trip(self):
        r = Reminders({"lunch": True, "unknown": 1})
        r.add_note(t(15), "16:00", "메모")
        again = Reminders(json.loads(json.dumps(r.data)))
        self.assertEqual(again.data, r.data)
        self.assertNotIn("unknown", again.data)
        self.assertEqual(Reminders().data["notes"], [])


if __name__ == "__main__":
    unittest.main()
