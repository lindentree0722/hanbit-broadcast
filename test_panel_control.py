import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
from live_cursor import LiveCursor
from replay_control import (command, seconds, replay_pid, ReplayControls,
                            PLAYER_KEYS, PLAYER_UNAVAILABLE)


class PanelTests(unittest.TestCase):
    def test_reserved_player_keys_do_not_send_commands(self):
        panel = SimpleNamespace(busy=False, status=Mock())
        with patch("replay_control.local_api") as api:
            for key in PLAYER_KEYS:
                ReplayControls.start(panel, key)
            api.assert_not_called()
        self.assertEqual(panel.status.set.call_count, 10)
        panel.status.set.assert_called_with(PLAYER_UNAVAILABLE)

    def test_replay_pid_uses_get_without_body(self):
        with patch("replay_control.http.client.HTTPSConnection") as connect:
            conn = connect.return_value
            conn.getresponse.return_value = Mock(status=200)
            conn.getresponse.return_value.read.return_value = b'{"processID":42}'
            self.assertEqual(replay_pid(), 42)
            conn.request.assert_called_once_with("GET", "/replay/game", None,
                                                {"Content-Type": "application/json"})
            conn.close.assert_called_once()

    def test_invalid_replay_pid(self):
        for value in (None, True, 0, -1, "42"):
            with self.assertRaises(ValueError):
                replay_pid(lambda path: {"processID": value})

    def test_camera_registration_is_session_scoped(self):
        panel = SimpleNamespace(modes={"d": "registered"}, camera_pid=42,
                                results=Mock())
        with patch("replay_control.replay_pid", return_value=43),              patch("replay_control.observe", return_value="register first") as observe:
            ReplayControls.run(panel, "space")
            self.assertEqual(panel.camera_pid, 43)
            self.assertEqual(panel.modes, {})
            observe.assert_called_once_with("d", {})
            panel.results.put.assert_called_once_with("register first")

    def test_backspace_and_return_use_replay_api(self):
        panel = SimpleNamespace(cursor=Mock(), state=Mock(), results=Mock())
        panel.cursor.rewind.return_value = {"time": 45}
        panel.cursor.restore.return_value = {"time": 60}
        with patch("replay_control.replay_pid", return_value=42):
            ReplayControls.run(panel, "backspace")
            ReplayControls.run(panel, "return")
        self.assertEqual(panel.cursor.rewind.call_args.args[0], 42)
        self.assertEqual(panel.cursor.restore.call_args.args[0], 42)
        self.assertEqual(panel.state.reset_samples.call_count, 2)

    def test_multiple_rewinds_and_return(self):
        cursor = LiveCursor(Mock(side_effect=[1, 3, 8]))
        api = Mock(side_effect=[dict(time=60), {}, dict(time=47), {}, dict(time=37,length=3000), {}])
        for _ in range(2):
            cursor.rewind(12, api, None, command)
        self.assertIsNone(cursor.restore(13, api, seconds))
        self.assertEqual(cursor.restore(12, api, seconds), dict(time=67, paused=False, speed=1))
        self.assertIsNone(cursor.restore(12, api, seconds))

    def test_failure_no_anchor(self):
        c = LiveCursor()
        with self.assertRaises(OSError):
            c.rewind(1, Mock(side_effect=[dict(time=20), OSError()]), None, command)
        self.assertIsNone(c.anchor)
