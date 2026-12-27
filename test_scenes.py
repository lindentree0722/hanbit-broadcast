import json
import unittest
from unittest.mock import Mock, patch
from urllib.request import urlopen

from broadcast_state import BroadcastState
from graphics_config import default
from scoreboard import BroadcastServer


class Scenes(unittest.TestCase):
    def setUp(self):
        self.labels = ("Blue", "Red", "Final")
        self.state = BroadcastState(self.labels)
        self.frame = dict(blue_kills=21, red_kills=12, clock=1791)

    def test_after_disconnect(self):
        self.state.accept(self.frame, 0)
        labels, frame = self.state.result_input()
        self.state.publish_result(labels, 1, frame)
        self.state.reset_samples()
        self.assertEqual(self.state.scene_data(default())['result'],
                         dict(winner=1, kills=[21, 12], clock=1791))

    def test_change_and_clear(self):
        self.state.publish_result(self.labels, 0, self.frame)
        self.state.clear_result()
        self.assertIsNone(self.state.scene_data(default())['result'])
        self.state.publish_result(self.labels, 0, self.frame)
        self.state.set_labels(('C','D','Final'))
        self.assertIsNone(self.state.scene_data(default())['result'])
        with self.assertRaises(ValueError):
            self.state.publish_result(self.labels, 0, self.frame)

    def test_invalid(self):
        for winner in (2, -1, True, None):
            with self.assertRaises(ValueError):
                self.state.publish_result(self.labels, winner, self.frame)
        with self.assertRaises(ValueError):
            self.state.publish_result(self.labels, 0, dict(self.frame, clock=-1))

    def test_scene_http(self):
        server = BroadcastServer(self.state, port=0, reader=Mock(side_effect=OSError))
        self.addCleanup(server.close)
        server.start()
        with urlopen(server.address+'/draft-full', timeout=2) as response:
            self.assertIn('/scene-state', response.read().decode())
        def read():
            with urlopen(server.address+'/scene-state', timeout=2) as response:
                return json.load(response)
        config = default()
        config['result'] = dict(winner=0,kills=[18,9],clock=1234)
        with patch('scoreboard.load_graphics', side_effect=lambda:json.loads(json.dumps(config))):
            self.assertIsNone(read()['result'])
            self.assertEqual(read()['teams'],[dict(name='Blue'),dict(name='Red')])
            self.state.publish_result(self.labels, 1, self.frame)
            self.assertEqual(read()['result']['winner'],1)
            self.state.clear_result()
            self.assertIsNone(read()['result'])

    def test_full_draft(self):
        slots = [""] * 20
        slots[0], slots[5], slots[10], slots[15] = "가렌", "아리", "-", "럭스"
        self.state.publish_draft(self.labels, slots)
        self.assertEqual(list(self.state.scene_data(default())["draft"]), slots)
        slots[1] = "가렌"
        with self.assertRaises(ValueError):
            self.state.publish_draft(self.labels, slots)
        self.assertFalse(self.state.draft_input()[1][1])
        self.state.set_labels(("A","B","다음 경기"))
        self.assertEqual(self.state.draft_input()[1], ("",)*20)
