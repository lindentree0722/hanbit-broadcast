import unittest
from unittest.mock import Mock, call
from player_view import player_view
from live_cursor import LiveCursor
from replay_control import command, seconds


class PanelTests(unittest.TestCase):
    def test_native_keys(self):
        api = lambda path: dict(processID=42, paused=False)
        send = Mock()
        for key in [*"12345","f1","f2","f3","f4","f5","space","s"]:
            player_view(key, api, send)
        self.assertEqual(send.call_args_list, [call(42,k) for k in "12345QWERTDS"])

    def test_missing_replay(self):
        send = Mock()
        with self.assertRaises(ValueError):
            player_view("1", lambda path: dict(processID=42), send)
        send.assert_not_called()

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
