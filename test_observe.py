import unittest
from unittest.mock import Mock, call
from replay_control import observe, VIEW


class ObserverTests(unittest.TestCase):
    def test_toggle_only_one_supported_field(self):
        for key, (field, _) in VIEW.items():
            api = Mock(side_effect=[{field: True}, {}, {field: False}])
            self.assertIn("꺼짐", observe(key, {}, api))
            self.assertEqual(api.call_args_list, [call(), call({field: False}), call()])

    def test_missing(self):
        for key in [*VIEW, "s", "d"]:
            api = Mock(return_value={})
            observe(key, {}, api)
            api.assert_called_once_with()

    def test_camera(self):
        modes = {}
        api = Mock(return_value={"cameraMode": "example1"})
        observe("save_d", modes, api)
        observe("save_s", modes, api)
        self.assertNotIn("s", modes)
        api = Mock(side_effect=[{"cameraMode":"example2"}, {}, {"cameraMode":"example1"}])
        self.assertEqual(observe("d", modes, api), "자동 카메라")
        api.assert_any_call({"cameraMode": "example1"})

    def test_unconfirmed(self):
        api = Mock(return_value={"interfaceAll": True})
        self.assertIn("미확인", observe("h", {}, api))
