from unittest import TestCase
from unittest.mock import Mock
from tkinter import ttk
from win_panel_keys import WindowKeys
from scene_keys import OperatorKeys, VK


class WindowsTests(TestCase):
    def setUp(self):
        reader = self.reader = WindowKeys.__new__(WindowKeys)
        reader.reset()
        reader.active = Mock(return_value=101)
        reader.ancestor = Mock(return_value=101)
        reader.foreground = Mock(return_value=101)
        self.down = set()
        reader.state = Mock(side_effect=lambda c: -128 if c in self.down else 0)
        k = self.keys = OperatorKeys.__new__(OperatorKeys)
        k.root = Mock()
        k.tag = "HanbitOperatorKeys"
        k.root.focus_get.return_value.bindtags.return_value = (k.tag,)
        k.root.grab_current.return_value = None
        k.native = reader
        k.activity, k.status, k.scene, k.replay, k.testing = [Mock() for _ in range(5)]
        k.testing.get.return_value = False

    def test_operate(self):
        k = self.keys
        k.read_window()
        for code in VK:
            self.down.add(code)
            k.read_window()
            k.read_window()
            self.down.clear()
            k.read_window()
        self.assertEqual(k.scene.call_count, 4)
        self.assertEqual(k.replay.call_count, len(VK)-4)

    def test_foreground(self):
        self.reader.foreground.return_value = 3
        self.keys.read_window()
        self.reader.state.assert_not_called()
        self.down.add(81)
        self.reader.foreground.return_value = 101
        self.keys.read_window()
        self.keys.scene.assert_not_called()

    def test_password_and_dialog(self):
        self.keys.root.grab_current.return_value = object()
        self.keys.read_window()
        self.keys.root.grab_current.return_value = None
        entry = Mock(spec=ttk.Entry)
        entry.bindtags.return_value = (self.keys.tag,)
        self.keys.root.focus_get.return_value = entry
        self.keys.read_window()
        self.reader.state.assert_not_called()

    def test_dry_run(self):
        self.keys.testing.get.return_value = True
        self.keys.read_window()
        self.down.add(81)
        self.keys.read_window()
        self.keys.status.set.assert_called_with("테스트 · Q → OBS")
        self.keys.scene.assert_not_called()
