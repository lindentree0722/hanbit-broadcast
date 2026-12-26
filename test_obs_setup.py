import json
import unittest
from unittest.mock import Mock, patch
from urllib.request import urlopen
from obs_setup import setup, NAMES, URLS, OBSError
from scoreboard import BroadcastServer


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.scenes = {"original": []}
        self.calls = []
        self.live = False
        self.client = Mock()
        self.client.scenes.side_effect = lambda: {"scenes": list(self.scenes), "current": "original"}
        self.client._request.side_effect = self.request

    def request(self, key, data=None):
        if key == "CreateScene":
            self.calls.append(key)
            self.scenes[data["sceneName"]] = []
            return {}
        if key == "CreateInput":
            self.calls.append(key)
            self.scenes[data["sceneName"]].append({"sourceName": data["inputName"],
                "inputKind": data["inputKind"], "settings": data["inputSettings"]})
            return {}
        if key == "GetSceneItemList":
            return {"sceneItems": self.scenes[data["sceneName"]]}
        return {"GetStreamStatus": {"outputActive": self.live},
                "GetVideoSettings": {"baseWidth": 1280, "baseHeight": 720},
                "GetInputKindList": {"inputKinds": ["browser_source"]},
                "GetInputList": {"inputs": []}}[key]

    def test_twice(self):
        setup(self.client)
        setup(self.client)
        self.assertEqual(self.calls, ["CreateScene", "CreateInput"] * 5)
        self.assertEqual(self.scenes["original"], [])
        for name, path in zip(NAMES, URLS):
            settings = self.scenes[name][0]["settings"]
            self.assertEqual(settings["url"], "http://127.0.0.1:8765" + path)
            self.assertEqual(settings["width"], 1280)

    def test_live(self):
        self.live = True
        with self.assertRaises(OBSError):
            setup(self.client)
        self.assertFalse(self.calls)

    def test_collision(self):
        self.scenes[NAMES[-1]] = []
        with self.assertRaises(OBSError):
            setup(self.client)
        self.assertFalse(self.calls)

    def test_sources(self):
        server = BroadcastServer(port=0, reader=Mock(side_effect=OSError))
        self.addCleanup(server.close)
        server.start()
        server.state.set_labels(["A", "B", "FINAL"])
        with patch("scoreboard.load_graphics", return_value=None), patch("scoreboard.CONFIG") as cfg:
            cfg.exists.return_value = False
            with urlopen(server.address + "/graphics-state", timeout=2) as response:
                self.assertEqual(json.load(response)["teams"][1]["name"], "B")
            for path in URLS:
                with urlopen(server.address + path, timeout=2) as response:
                    self.assertEqual(response.status, 200)
