import unittest
from camera_watch import CameraHistory, snapshot


class WatchTests(unittest.TestCase):
    def test_fields(self):
        self.assertEqual(snapshot(dict(cameraMode="some", cameraAttached=False,
                                       playerName="private")), ("some", False))
        self.assertEqual(snapshot(dict(cameraMode=2, cameraAttached=1)), (None, None))

    def test_changes(self):
        h = CameraHistory()
        for value in [False, False, True, False]:
            h.record("t", 1, ("a", value))
        self.assertEqual(len(h.rows), 3)
        h.record("t", None, None)
        h.record("t", 1, ("a", False))
        self.assertEqual(len(h.rows), 5)
        h.record("t", 2, ("a", False))
        self.assertEqual(len(h.rows), 1)

    def test_limit(self):
        h = CameraHistory()
        for n in range(80):
            h.record(str(n), 1, ("a", bool(n % 2)))
        self.assertEqual(len(h.rows), 40)
