import json
import unittest
from unittest.mock import patch
from urllib.request import urlopen
from timeline import Timeline, playback
from scoreboard import BroadcastServer


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.t = Timeline(lambda: self.now)
        self.t.sample(100)

    def step(self, delay, value, seeking=False, source="replay"):
        self.now += delay
        self.t.sample(value, seeking, source)
        return self.t.snapshot()

    def test_early_cover_and_one_wipe(self):
        early = self.step(.08, 100, True)
        self.assertEqual(early["cue"]["label"], "SEEK")
        self.assertFalse(early["replay"])
        rewind = self.step(.8, 85)
        self.assertTrue(rewind["replay"])
        self.assertEqual(early["cue"]["id"], rewind["cue"]["id"])
        self.assertEqual(rewind["cue"]["label"], "REPLAY")
        self.assertIsNone(self.step(.5, 86)["cue"])
        self.assertTrue(self.step(1, 87)["replay"])
        live = self.step(.1, 102)
        self.assertFalse(live["replay"])
        self.assertEqual(live["cue"]["label"], "LIVE")
        self.assertTrue(self.step(.5, 88)["replay"])

    def test_multiple_rewinds_partial_forward(self):
        self.step(.1, 85)
        self.step(.3, 70)
        self.assertFalse(self.step(.3, 85)["replay"])
        self.assertFalse(self.step(.3, 101)["replay"])

    def test_return_after_buffer_delay_then_repeat(self):
        # The return seek lands back on the original frame, behind wall time.
        for _ in range(3):
            self.step(.2, 85)
            for _ in range(6):
                self.assertTrue(self.step(1, 85)["replay"])
            result = self.step(.1, 100)
            self.assertFalse(result['replay'])
            self.assertEqual(result['cue']['label'], 'LIVE')

    def test_seek_finishes_after_jump(self):
        self.step(.2,85)
        for t in range(86,92):
            self.step(1,t)
        self.step(.2,100,True)
        self.assertFalse(self.step(.1,100.1)['replay'])

    def test_partial_seek_ends_replay_after_two_rewinds(self):
        self.step(.1,85)
        self.step(.1,70)
        for t in range(71,87):
            self.step(1,t)
        self.assertFalse(self.step(.2,101)['replay'])
        self.assertFalse(self.step(.2,116)['replay'])

    def test_partial_skip_with_sticky_seek_fires_exactly_once(self):
        self.step(.1, 85)
        self.assertIsNone(self.step(1.5, 85, True)['cue'])
        result = self.step(.1, 90, True)
        self.assertFalse(result['replay'])
        self.assertEqual(result['cue']['label'], 'LIVE')
        self.assertEqual(result['cue']['id'], self.step(.1, 100, True)['cue']['id'])
        self.assertTrue(self.step(.1, 85)['replay'])

    def test_game_clock_fallback(self):
        self.step(3, 100, source='game')
        self.step(1, 85, source='game')
        for i in range(1, 6):
            self.assertTrue(self.step(.5, 85 + i // 2, source='game')['replay'])
        self.assertFalse(self.step(1, 94, source='game')['replay'])

    def test_small_jitter_and_no_direction(self):
        self.assertIsNone(self.step(.1, 99)["cue"])
        self.step(.1, 100, True)
        self.assertFalse(self.step(1.3, 115)["replay"])
        self.assertIsNone(self.t.snapshot()["cue"])

    def test_session_gap_and_disable(self):
        self.step(.1, 85)
        self.now += 3
        self.assertFalse(self.t.snapshot()["replay"])
        self.assertIsNone(self.step(.1, 2)["cue"])
        self.t.enable(False)
        self.assertIsNone(self.step(.1, 1)["cue"])

    def test_edge_and_stuck_seeking(self):
        self.step(.1,85)
        self.step(.1,100,True)
        self.assertFalse(self.step(.8,100,True)['replay'])
        self.t.sample(100, length=101)
        self.t.sample(85, length=101)
        for _ in range(4):
            self.now += 1
            self.t.sample(85, length=101)
        self.t.sample(99, length=101)
        self.assertFalse(self.t.snapshot()['replay'])

    def test_source_priority(self):
        self.assertFalse(self.step(.1, 65, source="game")["replay"])
        self.step(3, 100, source="game")
        self.assertTrue(self.step(.5, 85, source="game")["replay"])

    def test_playback_boundary(self):
        with patch("timeline.http.client.HTTPSConnection") as connect:
            res = connect.return_value.getresponse.return_value
            res.status = 200
            res.read.return_value = b'{"time": 100, "length": 101, "seeking":false}'
            self.t.sample(*playback())
            self.t.sample(85, length=101)
            for _ in range(5):
                self.now += 1
                self.t.sample(85, length=101)
            # Catch up in small steps instead of a single large seek.
            for i in range(86,100):
                self.t.sample(i, length=101)
            self.assertFalse(self.t.snapshot()['replay'])

    def test_only_get(self):
        with patch("timeline.http.client.HTTPSConnection") as connect:
            conn = connect.return_value
            res = conn.getresponse.return_value
            res.status = 200
            res.read.return_value = b'{"time":42,"seeking":true}'
            self.assertEqual(playback(), (42, True))
            conn.request.assert_called_once_with("GET", "/replay/playback")
            conn.close.assert_called_once()

    def test_overlay_independent_of_scores(self):
        server = BroadcastServer(port=0, reader=lambda: (_ for _ in ()).throw(OSError()))
        self.addCleanup(server.close)
        server.start()
        server.timeline.sample(100)
        server.timeline.sample(85)
        def overlay():
            with urlopen(server.address + "/overlay", timeout=2) as res:
                return json.load(res)
        self.assertTrue(overlay()["replay"])
        self.assertIsNone(overlay()["score"])
        server.state.hide()
        self.assertFalse(overlay()["replay"])
        self.assertIsNone(overlay()["cue"])
