import unittest
from objective_clock import LiveObjectives

class Restore(unittest.TestCase):
    def test_live_only(self):
        live = LiveObjectives()
        live.project(1,1300,dict(vision=dict(dragon=80,baron=120),dragons=[['Air'],[]]))
        blank = dict(timers={})
        self.assertEqual(live.project(1,1280,blank),blank)
        self.assertEqual(live.project(1,1310,blank),dict(timers={'용':70,'바론':110},dragons=[['Air'],[]]))
        self.assertFalse(live.project(1,1420,blank)['timers'])
        self.assertEqual(live.project(2,1310,blank),blank)

    def test_tick(self):
        from objective_clock import at_tick
        values = dict(grubs=230,dragon=49)
        self.assertEqual(at_tick(values,251,252),dict(grubs=229,dragon=48))
        self.assertEqual(at_tick(values,251,251),values)

    def test_reset(self):
        from scoreboard import BroadcastServer
        s = BroadcastServer(port=0)
        self.addCleanup(s.http.server_close)
        old = s.state.generation()
        s.reset_match(True)
        self.assertGreater(s.state.generation(),old)
        self.assertFalse(s.state.snapshot()['waiting'])
        self.assertIsNone(s.state.snapshot()['frame'])
