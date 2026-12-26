import queue
import unittest
from unittest.mock import Mock, patch
from live_cursor import LiveCursor
from replay_control import ReplayControls, SeekPending, command, confirm_seek, seconds


class RepeatSeekTests(unittest.TestCase):
    def test_two_cycles(self):
        cursor = LiveCursor(Mock(side_effect=[0, 4, 5, 9]))
        state = {"time": 100, "length": 500}
        writes = []
        def api(body=None):
            if body:
                writes.append(body["time"])
                state.update(body)
            return state.copy()
        for _ in range(2):
            cursor.rewind(10, api, None, command)
            cursor.restore(10, api, seconds, lambda t: confirm_seek(10, t, api, lambda: 10, Mock()))
        self.assertEqual(writes, [85, 104, 89, 108])

    def test_queue_once(self):
        p = ReplayControls.__new__(ReplayControls)
        p.pending = []
        p.busy, p.active, p.status, p.results = True, "return", Mock(), queue.Queue()
        p.start("backspace")
        p.start("backspace")
        p.completed_pid = 10
        p.results.put("ok")
        with patch.object(p, "start") as launch:
            p.finish()
            launch.assert_called_once_with("backspace", 10)

    def test_failed_restore_keeps_anchor(self):
        cursor = LiveCursor(lambda: 2)
        cursor.anchor = (10, 100, 0)
        api = Mock(side_effect=[dict(time=85), {}])
        with self.assertRaises(SeekPending):
            cursor.restore(10, api, seconds, Mock(side_effect=SeekPending()))
        self.assertEqual(cursor.anchor, (10, 100, 0))

    def test_late_timeline(self):
        api = Mock(side_effect=[dict(time=85), dict(time=100,seeking=True), dict(time=101)])
        confirm_seek(10, 100, api, lambda:10, Mock())
        self.assertEqual(api.call_count, 3)

    def test_changed_session(self):
        with self.assertRaises(SeekPending):
            confirm_seek(10, 100, lambda:dict(time=100), lambda:11, Mock())

    def test_timeout_no_write(self):
        api = Mock(return_value=dict(time=85))
        with self.assertRaises(SeekPending):
            confirm_seek(10, 100, api, lambda:10, Mock())
        self.assertTrue(all(not c.args for c in api.call_args_list))

    def test_fast_three_keys_and_cancellation(self):
        p = ReplayControls.__new__(ReplayControls)
        p.pending, p.active, p.busy = [], "backspace", True
        p.status, p.results = Mock(), queue.Queue()
        p.start("return")
        p.start("backspace")
        self.assertEqual(p.pending, ["return", "backspace"])
        p.results.put("failed")
        p.completed_pid = None
        p.finish()
        self.assertEqual(p.pending, [])

    def test_first_rewind_no_effect_then_return(self):
        p = ReplayControls.__new__(ReplayControls)
        p.skip_wipe, p.state, p.results = True, Mock(), queue.Queue()
        p.cursor = LiveCursor(lambda: 1)
        state = {"time": 100.0, "length": 200}
        def api(body=None):
            if body:
                state.update(body)
            return state.copy()
        with patch("replay_control.replay_pid", return_value=9), patch("replay_control.playback", api):
            for key, expected in [("backspace",85), ("return",100), ("backspace",85)]:
                p.run(key)
                self.assertEqual(state["time"], expected)
                self.assertIn("수락", p.results.get_nowait())
        p.state.wipe.begin.assert_not_called()

    def test_no_double_post_on_timeout(self):
        from replay_wipe import OverlayTimeout
        p = ReplayControls.__new__(ReplayControls)
        p.skip_wipe, p.state, p.results = False, Mock(), queue.Queue()
        p.cursor = LiveCursor()
        p.state.wipe.begin.side_effect = OverlayTimeout()
        with patch("replay_control.replay_pid", return_value=9), patch(
                "replay_control.playback", return_value={"time":100}) as api:
            p.run("backspace")
            api.assert_called_once_with()
            self.assertIn("효과 없이", p.results.get_nowait())
