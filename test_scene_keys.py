import unittest
from unittest.mock import Mock, call
from tkinter import ttk
from types import SimpleNamespace
from scene_keys import OperatorKeys, VK
from obs_panel import OBSPanel


class SceneTests(unittest.TestCase):
    def setUp(self):
        self.keys = k = OperatorKeys.__new__(OperatorKeys)
        k.windows = True
        k.held = set()
        k.testing, k.status, k.scene, k.replay = Mock(), Mock(), Mock(), Mock()
        k.testing.get.return_value = False

    def event(self, code, state=0, widget=None):
        return SimpleNamespace(keysym="??", keycode=code, state=state, widget=widget or object())

    def test_windows_routing_and_repeat(self):
        for code, name in VK.items():
            event = self.event(code)
            self.keys.press(event)
            self.keys.press(event)
            self.keys.release(event)
        self.assertEqual(self.keys.scene.call_args_list, [call(i) for i in range(4)])
        self.assertEqual(self.keys.replay.call_args_list,
                         [call(k) for k in VK.values() if k not in "qwer"])

    def test_edit_and_modifiers(self):
        for code in VK:
            for kind in (ttk.Entry, ttk.Combobox):
                self.keys.press(self.event(code, widget=Mock(spec=kind)))
            for state in (1, 4, 8, 0x20000):
                self.keys.press(self.event(code, state))
        self.keys.replay.assert_not_called()
        self.keys.scene.assert_not_called()

    def test_dry_run(self):
        self.keys.testing.get.return_value = True
        for code in VK:
            self.keys.press(self.event(code))
        self.keys.scene.assert_not_called()
        self.keys.replay.assert_not_called()
        self.assertIn("테스트", self.keys.status.set.call_args.args[0])

    def test_mvp(self):
        self.keys.press(self.event(53, 5))
        self.keys.scene.assert_called_once_with(4)

    def test_keysym_fallback(self):
        self.keys.windows = False
        for key in ("Q", "F1", "KP_1", "KP_Enter", "BackSpace"):
            event = self.event(0)
            event.keysym = key
            self.keys.press(event)
        self.keys.scene.assert_called_once_with(0)
        self.assertEqual(self.keys.replay.call_args_list, [call(k) for k in ("f1","1","return","backspace")])

    def test_poll_waits(self):
        panel = Mock(connected=True, busy=True, action="poll")
        OBSPanel.shortcut(panel, 2)
        self.assertEqual(panel.pending_key[0], 2)
        panel.switch.assert_not_called()
