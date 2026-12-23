import json
import threading
import unittest
from obs_control import OBSClient, OBSError, authentication


class FakeSocket:
    def __init__(self, *, auth=True, disconnect_after_switch=False, mismatch=False):
        hello = {"rpcVersion": 1}
        if auth:
            hello["authentication"] = {"salt": "test-salt", "challenge": "test-challenge"}
        self.pending = [{"op": 0, "d": hello}]
        self.sent = []
        self.current = "대기"
        self.closed = False
        self.disconnect = disconnect_after_switch
        self.mismatch = mismatch

    def send(self, raw):
        msg = json.loads(raw)
        self.sent.append(msg)
        if msg["op"] == 1:
            self.pending.append({"op": 2, "d": {"negotiatedRpcVersion": 1}})
            return
        req = msg["d"]
        name = req["requestType"]
        response = {}
        if name == "GetSceneList":
            response = {"currentProgramSceneName": self.current,
                        "scenes": [{"sceneName": "대기"}, {"sceneName": "경기"}]}
        elif name == "SetCurrentProgramScene":
            self.current = req["requestData"]["sceneName"]
            if self.disconnect:
                return
        else:
            raise AssertionError("unexpected mutation")
        self.pending.append({"op": 7, "d": {"requestType": name,
            "requestId": "wrong" if self.mismatch else req["requestId"],
            "requestStatus": {"result": True}, "responseData": response}})

    def recv(self, timeout):
        if not self.pending:
            raise TimeoutError()
        return json.dumps(self.pending.pop(0))

    def close(self):
        self.closed = True

    def mutations(self):
        return [s for s in self.sent if s["op"] == 6 and s["d"]["requestType"] == "SetCurrentProgramScene"]


class OBSTests(unittest.TestCase):
    def client(self, **kwargs):
        ws = FakeSocket(**kwargs)
        c = OBSClient(lambda: ws)
        self.addCleanup(c.close)
        return c, ws

    def test_auth_and_initial_read_only(self):
        c, ws = self.client()
        status = c.open("fake-password")
        self.assertEqual(status["current"], "대기")
        self.assertEqual(ws.sent[0]["d"]["authentication"],
                         authentication("fake-password", "test-salt", "test-challenge"))
        self.assertNotIn("fake-password", json.dumps(ws.sent))
        self.assertFalse(ws.mutations())

    def test_authenticated_server_required(self):
        c, ws = self.client(auth=False)
        with self.assertRaises(OBSError):
            c.open("fake-password")
        self.assertTrue(ws.closed)
        self.assertEqual(ws.sent, [])

    def test_switch_single_and_verify(self):
        c, ws = self.client()
        c.open("fake-password")
        status, verified = c.switch("경기")
        self.assertTrue(verified)
        self.assertEqual(status["current"], "경기")
        self.assertEqual(len(ws.mutations()), 1)
        c.switch("경기")
        self.assertEqual(len(ws.mutations()), 1)

    def test_missing_scene_never_sent(self):
        c, ws = self.client()
        c.open("fake-password")
        with self.assertRaises(OBSError):
            c.switch("없음")
        self.assertEqual(ws.mutations(), [])

    def test_uncertain_switch_never_retried(self):
        c, ws = self.client(disconnect_after_switch=True)
        c.open("fake-password")
        with self.assertRaises(OBSError):
            c.switch("경기")
        self.assertEqual(len(ws.mutations()), 1)
        self.assertTrue(ws.closed)
        self.assertIsNone(c.ws)

    def test_wrong_response_id_disconnects(self):
        c, ws = self.client(mismatch=True)
        with self.assertRaises(OBSError):
            c.open("fake-password")
        self.assertTrue(ws.closed)

    def test_real_websocket_transport(self):
        try:
            from websockets.sync.server import serve
            from websockets.sync.client import connect
        except ImportError:
            self.skipTest("optional OBS dependency not installed")
        fake = FakeSocket()
        def handler(ws):
            ws.send(fake.recv(1))
            try:
                while True:
                    fake.send(ws.recv(timeout=5))
                    ws.send(fake.recv(1))
            except Exception:
                return
        server = serve(handler, "127.0.0.1", 0, subprotocols=["obswebsocket.json"])
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.socket.getsockname()[1]
        c = OBSClient(lambda: connect(f"ws://127.0.0.1:{port}",
                         subprotocols=["obswebsocket.json"], proxy=None,
                         open_timeout=2, close_timeout=1))
        try:
            c.open("fake-password")
            self.assertTrue(c.switch("경기")[1])
        finally:
            c.close()
            server.shutdown()
            thread.join(2)
