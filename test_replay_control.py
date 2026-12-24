import unittest
from unittest.mock import Mock
from types import SimpleNamespace
from tkinter import ttk
from replay_control import command, ReplayControls
from broadcast_state import BroadcastState


class ReplayTests(unittest.TestCase):
    def test_seek(self):
        for key, now, target in [('backspace', 8, 0), ('backspace', 61, 46),
                                 ('j', 5, 20), ('j', 99, 100)]:
            api = Mock(return_value={'time': now, 'length': 100})
            command(key, api)
            api.assert_called_with({'time': target})

    def test_pause(self):
        for paused in [True, False]:
            api = Mock(return_value={'paused': paused})
            command('p', api)
            api.assert_called_with({'paused': not paused})

    def test_bad_state(self):
        api = Mock(return_value={'time': float('nan')})
        with self.assertRaises(ValueError):
            command('backspace', api)
        api.assert_called_once_with()

    def test_no_repeat_or_edit(self):
        panel = Mock(held=set())
        event = SimpleNamespace(keysym='BackSpace', state=0, widget=Mock(spec=ttk.Entry))
        ReplayControls.press(panel, event)
        panel.start.assert_not_called()
        event.widget = object()
        ReplayControls.press(panel, event)
        ReplayControls.press(panel, event)
        panel.start.assert_called_once_with('backspace')

    def test_timeline(self):
        state = BroadcastState()
        frame = dict(clock=60, blue_kills=2, red_kills=1)
        state.accept(frame, 0)
        state.set_manual(frame)
        state.hide()
        state.reset_samples()
        self.assertFalse(state.accept(frame, 0))
        self.assertTrue(state.snapshot()['hidden'])
        self.assertEqual(state.snapshot()['mode'], 'manual')
        self.assertFalse(state.snapshot()['fresh'])

    def test_covered_before_seek(self):
        from replay_wipe import ReplayWipe
        from threading import Thread
        import time
        wipe = ReplayWipe()
        wipe.poll()
        api = Mock(return_value={"time": 45})
        thread = Thread(target=command, args=("backspace", api, wipe))
        thread.start()
        for _ in range(50):
            token = wipe.poll()
            if token:
                break
            time.sleep(.01)
        api.assert_called_once_with()
        self.assertFalse(wipe.acknowledge("old"))
        self.assertTrue(wipe.acknowledge(token))
        thread.join(2)
        api.assert_called_with({"time": 30})
        self.assertIsNone(wipe.poll())

    def test_failed_cover_cancels_seek(self):
        from replay_wipe import ReplayWipe, OverlayTimeout
        wipe = ReplayWipe()
        wipe.poll()
        wipe.covered.wait = Mock(return_value=False)
        api = Mock(return_value={"time": 45})
        with self.assertRaises(OverlayTimeout):
            command("backspace", api, wipe)
        api.assert_called_once_with()
        self.assertIsNone(wipe.poll())

    def test_no_overlay_or_other_key(self):
        from replay_wipe import ReplayWipe
        wipe = ReplayWipe()
        api = Mock(return_value={"time": 30})
        command("backspace", api, wipe)
        api.assert_called_with({"time": 15})
        wipe.poll()
        command("j", api, wipe)
        api.assert_called_with({"time": 45})
