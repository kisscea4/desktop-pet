import unittest

from flash import Teams


class TeamsTest(unittest.TestCase):
    def test_burst_is_one(self):
        t = Teams()
        self.assertEqual([t.flashed("ms-teams.exe", x) for x in (100, 101, 102, 103)], [True, False, False, False])

    def test_new_message_after_rest(self):
        t = Teams()
        self.assertEqual([t.flashed("ms-teams.exe", x) for x in (100, 130, 161, 250)], [True, False, True, True])

    def test_other_programs_are_ignored(self):
        t = Teams()
        self.assertFalse(t.flashed("outlook.exe", 100))
        self.assertTrue(t.flashed("teams.exe", 101))


if __name__ == "__main__":
    unittest.main()
