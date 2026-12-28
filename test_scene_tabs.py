import unittest
from unittest.mock import Mock, patch
from desktop import Panel
from obs_setup import SLOTS, URLS


class SceneTabsTest(unittest.TestCase):
    def setUp(self):
        self.panel = Panel.__new__(Panel)
        for name in ('server','tabs','address','switch_label','obs_panel','open_obs'):
            setattr(self.panel, name, Mock())
        self.panel.server.address = 'http://localhost:8765'
        self.obs = self.panel.obs_panel
        self.obs.closed = self.obs.busy = False
        self.obs.connected = True

    def test_browsing_does_not_switch_program(self):
        for index, name in enumerate(SLOTS):
            self.panel.tabs.index.return_value = index
            self.panel.scene_selected(None)
            self.panel.address.set.assert_called_with(self.panel.server.address + URLS[index])
            self.panel.switch_label.set.assert_called_with(name + ' 장면으로 전환')
            self.obs.switch.assert_not_called()
            self.panel.switch_scene()
            self.obs.switch.assert_called_once_with(index)
            self.obs.switch.reset_mock()

    def test_disconnected_or_busy(self):
        self.obs.connected = False
        self.panel.switch_scene()
        self.panel.open_obs.assert_called_once()
        self.obs.connected = self.obs.busy = True
        with patch('desktop.messagebox.showinfo') as notice:
            self.panel.root = Mock()
            self.panel.switch_scene()
            notice.assert_called_once()
        self.obs.switch.assert_not_called()
