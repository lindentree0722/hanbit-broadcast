import json
import threading
import unittest
from urllib.request import urlopen
from broadcast_state import BroadcastState
from scoreboard import BroadcastServer


def frame(clock=10, blue=1, red=2):
    return dict(clock=clock, blue_kills=blue, red_kills=red)


class BroadcastTests(unittest.TestCase):
    def setUp(self):
        self.now = 100
        self.state = BroadcastState(clock=lambda: self.now)
        self.gen = self.state.generation()

    def test_atomic_reject(self):
        self.assertTrue(self.state.accept(frame(), self.gen))
        self.now += 1
        self.assertFalse(self.state.accept(frame(11, 0, 4), self.gen))
        self.assertEqual(self.state.snapshot()["frame"], frame())
        self.assertFalse(self.state.accept(frame(50, 3, 4), self.gen))
        self.assertTrue(self.state.accept(frame(11, 2, 4), self.gen))

    def test_stale_and_recover(self):
        self.state.accept(frame(), self.gen)
        self.now += 3
        self.assertIsNone(self.state.snapshot()["output"])
        self.assertTrue(self.state.accept(frame(13), self.gen))
        self.assertIsNotNone(self.state.snapshot()["output"])

    def test_manual_survives_disconnect(self):
        self.state.set_manual(frame(8, 0, 0))
        self.state.accept(frame(), self.gen)
        self.now += 100
        status = self.state.snapshot()
        self.assertEqual(status["mode"], "manual")
        self.assertFalse(status["fresh"])
        self.assertEqual(status["output"]["clock"], 8)

    def test_reset_discards_inflight(self):
        self.state.accept(frame(), self.gen)
        self.state.set_manual(frame(2))
        self.state.resume_auto()
        self.assertFalse(self.state.accept(frame(11), self.gen))
        self.assertIsNone(self.state.snapshot()["output"])
        self.assertTrue(self.state.accept(frame(1, 0, 0), self.state.generation()))

    def test_hide_persists_across_reset(self):
        self.state.set_manual(frame())
        self.state.hide()
        self.state.resume_auto()
        self.state.accept(frame(), self.state.generation())
        self.assertIsNone(self.state.snapshot()["output"])
        self.state.hide(False)
        self.assertEqual(self.state.snapshot()["output"]["blue_kills"], 1)

    def test_invalid_manual_preserves_previous(self):
        self.state.set_manual(frame())
        with self.assertRaises(ValueError):
            self.state.set_manual(frame(1, -1))
        self.assertEqual(self.state.snapshot()["frame"], frame())

    def test_labels_atomic(self):
        self.state.set_labels([" A ", "B", "결승"])
        with self.assertRaises(ValueError):
            self.state.set_labels(["A", "", "결승"])
        self.assertEqual(self.state.snapshot()["labels"], ["A", "B", "결승"])

    def test_snapshot_is_copy(self):
        self.state.accept(frame(), self.gen)
        v = self.state.snapshot()
        v["frame"]["clock"] = 999
        v["output"]["labels"][0] = "changed"
        self.assertEqual(self.state.snapshot()["frame"], frame())
        self.assertNotEqual(self.state.snapshot()["labels"][0], "changed")

    def test_http_manual_during_collection_failure(self):
        reached = threading.Event()
        def reader():
            reached.set()
            raise OSError("mock disconnected")
        server = BroadcastServer(self.state, port=0, reader=reader)
        self.addCleanup(server.close)
        server.start()
        self.assertTrue(reached.wait(2))
        def output():
            with urlopen(server.address + "/state", timeout=2) as res:
                return json.load(res)
        self.assertIsNone(output())
        self.state.set_manual(frame())
        self.assertEqual(output()["red_kills"], 2)
        self.state.hide()
        self.assertIsNone(output())
        self.state.resume_auto()
        self.state.hide(False)
        self.assertIsNone(output())
        for path in ("/", "/graphics", "/graphics-state"):
            with urlopen(server.address + path, timeout=2) as res:
                self.assertEqual(res.status, 200)

    def test_native_rewind_and_live_return(self):
        for initial, target in [(frame(100, 4, 3), frame(85, 2, 3)),
                                (frame(86, 2, 3), frame(103, 4, 4))]:
            self.state.accept(initial, self.gen)
            self.now += .5
            self.assertFalse(self.state.accept(target, self.gen))
            self.assertIsNone(self.state.snapshot()["output"])
            self.now += .5
            self.assertTrue(self.state.accept(target, self.gen))
            self.assertEqual(self.state.snapshot()["frame"], target)

    def test_seek_preserves_manual_and_hidden(self):
        self.state.accept(frame(100), self.gen)
        self.state.set_manual(frame(70))
        self.state.hide()
        self.state.accept(frame(85), self.gen)
        self.state.accept(frame(86), self.gen)
        self.assertEqual(self.state.snapshot()["frame"], frame(70))
        self.assertIsNone(self.state.snapshot()["output"])

    def test_single_outlier_cannot_replace_timeline(self):
        self.state.accept(frame(100), self.gen)
        self.state.accept(frame(20), self.gen)
        self.assertTrue(self.state.accept(frame(101), self.gen))
        self.assertEqual(self.state.snapshot()["frame"], frame(101))

    def test_conflicting_seek_samples_stay_hidden(self):
        for t in (100, 85, 45, 65):
            self.state.accept(frame(t), self.gen)
        self.assertIsNone(self.state.snapshot()["output"])
        self.state.accept(frame(66), self.gen)
        self.assertEqual(self.state.snapshot()["frame"], frame(66))
