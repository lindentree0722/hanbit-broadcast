import tempfile
import unittest
from pathlib import Path
from match_state import Match


class StateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.db"
        self.m = self.open_game("a")
        self.m.update("blue_kills", 2, 10)

    def open_game(self, game):
        match = Match(self.path, game)
        self.addCleanup(match.close)
        return match

    def test_reject_bad_values(self):
        for value in (True, -1, 1, 1.5, None, "5", 1000):
            self.assertFalse(self.m.update("blue_kills", value, 11))
        self.assertEqual(self.m.view(11)["blue_kills"]["value"], 2)

    def test_delay(self):
        for time, status in [(12,"fresh"), (13,"delayed"), (20,"hidden")]:
            self.assertEqual(self.m.view(time)["blue_kills"]["status"], status)
        self.assertIsNone(self.m.view(20)["blue_kills"]["value"])

    def test_manual(self):
        self.m.update("blue_kills", 1, 11, "manual")
        self.assertFalse(self.m.update("blue_kills", 3, 15))
        self.assertEqual(self.m.view(100)["blue_kills"]["value"], 1)
        self.m.update("blue_kills", None, 101, "manual")
        self.assertFalse(self.m.update("blue_kills", 3, 99))
        self.assertTrue(self.m.update("blue_kills", 3, 102))

    def test_recovery(self):
        self.assertTrue(self.m.event("first"))
        self.m.close()
        restored = self.open_game("a")
        self.assertFalse(restored.event("first"))
        self.assertEqual(restored.view(11)["blue_kills"]["value"], 2)

    def test_isolation(self):
        self.assertEqual(self.open_game("b").view(10), {})

    def test_outliers(self):
        for key in ("clock", "red_gold"):
            self.m.update(key, 100, 10)
            self.assertFalse(self.m.update(key, 9000, 11, "ocr"))
            self.assertTrue(self.m.update(key, 101, 11))

    def test_old_packet(self):
        self.assertFalse(self.m.update("blue_kills", 4, 9))
