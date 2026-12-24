import unittest
from unittest.mock import Mock, call
from scene_keys import SceneKeys
from obs_panel import OBSPanel
import time


class SceneTests(unittest.TestCase):
    def test_conflict_rolls_back(self):
        keys = SceneKeys()
        user = Mock()
        user.RegisterHotKey.side_effect = [1, 1, 0]
        keys.listen(user)
        self.assertEqual(keys.events.get_nowait()[0], "error")
        self.assertEqual(user.UnregisterHotKey.call_args_list, [call(None, 1), call(None, 2)])

    def test_mapping_and_release(self):
        keys = SceneKeys()
        user = Mock()
        def receive(ptr, *args):
            ptr._obj.wParam = 3
            keys.stop.set()
            return 1
        user.PeekMessageW.side_effect = receive
        keys.listen(user)
        self.assertEqual(user.RegisterHotKey.call_args_list,
                         [call(None, n, 0x4000, 0x6F+n) for n in range(1, 5)])
        self.assertEqual(keys.events.get_nowait()[0], "ready")
        self.assertEqual(keys.events.get_nowait()[1][0], 2)
        self.assertEqual(user.UnregisterHotKey.call_count, 4)

    def test_unmodified_function_keys_only(self):
        panel = Mock()
        for index in range(4):
            OBSPanel.function_key(panel, Mock(state=0), index)
        for mask in (1, 4, 8, 0x20000):
            OBSPanel.function_key(panel, Mock(state=mask), 3)
        self.assertEqual(panel.shortcut.call_args_list, [call(i) for i in range(4)])

    def test_poll_and_stale(self):
        panel = Mock(connected=True, busy=True, action="poll", pending_key=None)
        panel.keys = SceneKeys()
        panel.keys.events.put(("key", (1, time.monotonic())))
        OBSPanel.check_keys(panel)
        panel.switch.assert_not_called()
        panel.busy = False
        OBSPanel.check_keys(panel)
        panel.switch.assert_called_once_with(1)
        panel.keys.events.put(("key", (3, time.monotonic()-2)))
        OBSPanel.check_keys(panel)
        panel.switch.assert_called_once_with(1)
