import unittest
from unittest.mock import Mock, call
from spectator_selection import Selection, SLOTS


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.s = Selection()
        self.api = Mock(return_value={"selectionName": "private"})
        self.pid = Mock(return_value=2)
        self.do("register:1")
        self.api.reset_mock()

    def do(self, key):
        return self.s.perform(key, self.pid, self.api, lambda _: None)

    def test_all_slots(self):
        for i, k in enumerate(SLOTS):
            self.api.return_value = {"selectionName": str(i)}
            self.assertIn("등록 완료", self.do("register:" + k))
        self.assertEqual(len(self.s.targets), 10)

    def test_readback(self):
        self.api.side_effect = [{"selectionName": "other"}, {}, {"selectionName": "private"}]
        text = self.do("1")
        self.assertIn("선택값 일치", text)
        self.assertNotIn("private", text)
        self.assertEqual(self.api.call_args_list, [call(), call({"selectionName": "private"}), call()])

    def test_not_applied(self):
        self.api.return_value = {"selectionName": "other"}
        self.assertIn("미확인", self.do("1"))
        self.assertEqual(sum(bool(c.args) for c in self.api.call_args_list), 1)

    def test_session(self):
        self.pid.return_value = 3
        self.assertIn("미등록", self.do("1"))
        self.api.assert_not_called()

    def test_missing_and_duplicate(self):
        self.assertIn("다른 키", self.do("register:f1"))
        self.api.return_value = {"selectionName": ""}
        self.assertIn("선택값 없음", self.do("register:2"))
        self.assertEqual(len(self.s.targets), 1)

    def test_changed_during_read(self):
        self.pid.side_effect = [2, 3]
        self.api.return_value = {"selectionName": "other"}
        self.assertIn("경기 변경", self.do("1"))
        self.api.assert_called_once_with()

    def test_attach_and_restore(self):
        state = dict(selectionName="private", cameraAttached=False)
        def render(body=None):
            if body:
                state.update(body)
            return state.copy()
        api = Mock(side_effect=render)
        for enable in (True, False):
            self.s.attachment(enable, self.pid, api, lambda _: None)
            self.assertEqual(self.s.follow, enable)
            self.assertEqual(state["cameraAttached"], enable)
        self.assertEqual([c for c in api.call_args_list if c.args],
                         [call({"cameraAttached": True}), call({"cameraAttached": False})])

    def test_reject_unregistered_target(self):
        self.api.return_value = dict(selectionName="other", cameraAttached=False)
        self.s.attachment(True, self.pid, self.api)
        self.api.assert_called_once_with()

    def test_reject_stale_restore(self):
        self.s.original = False
        self.pid.return_value = 77
        self.s.attachment(False, self.pid, self.api)
        self.api.assert_not_called()

    def test_ignored_attach(self):
        self.api.return_value = dict(selectionName="private", cameraAttached=False)
        self.s.attachment(True, self.pid, self.api, lambda _: None)
        self.assertFalse(self.s.follow)

    def test_follow_reapplied(self):
        self.s.follow = True
        self.api.side_effect = [{"selectionName":"other"}, {},
            {"selectionName":"private","cameraAttached":False}, {},
            {"selectionName":"private","cameraAttached":True}]
        self.assertIn("ON", self.do("1"))
        self.api.assert_any_call({"cameraAttached":True})
