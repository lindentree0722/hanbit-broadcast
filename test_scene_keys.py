import unittest
from unittest.mock import Mock, call
from tkinter import ttk
from scene_keys import bind_scenes
from obs_panel import OBSPanel


class SceneTests(unittest.TestCase):
    def test_panel_bindings(self):
        window, dispatch = Mock(), Mock()
        bind_scenes(window, dispatch)
        callbacks = {c.args[0]: c.args[1] for c in window.bind.call_args_list}
        for key in "qwer":
            callback = callbacks[f"<KeyPress-{key}>"]
            callback(Mock(state=0, widget=Mock(spec=ttk.Entry)))
            callback(Mock(state=4, widget=object()))
            callback(Mock(state=0, widget=object()))
        self.assertEqual(dispatch.call_args_list, [call(i) for i in range(4)])
        self.assertFalse(any("F" in k for k in callbacks))

    def test_poll_waits(self):
        panel = Mock(connected=True, busy=True, action="poll")
        OBSPanel.shortcut(panel, 2)
        self.assertEqual(panel.pending_key[0], 2)
        panel.switch.assert_not_called()
