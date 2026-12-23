import unittest
from probe_report import summarize


class ProbeTest(unittest.TestCase):
    def setUp(self):
        self.data = dict(version=1, mode="replay", samples=[
            dict(playback="ok", replayTime=i, all="http_404",
                 teams={s:dict(players=5, kda=5) for s in ("ORDER","CHAOS")})
            for i in range(3)])

    def test_playback_independent(self):
        result = summarize(self.data)
        self.assertEqual(result["replayTime"], "advancing")
        self.assertEqual(result["all"], 0)
        self.assertEqual(result["gameTime"], "incomplete")

    def test_incomplete(self):
        self.data["samples"][1]["teams"]["ORDER"]["kda"] = 4
        self.assertEqual(summarize(self.data)["kda_full_frames"], 2)

    def test_pause(self):
        self.data["samples"][1]["replayTime"] = 0
        self.assertEqual(summarize(self.data)["replayTime"], "check playback")

    def test_bad_report(self):
        self.data["samples"].pop()
        with self.assertRaises(ValueError):
            summarize(self.data)
