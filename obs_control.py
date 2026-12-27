"""OBS WebSocket 5.x, restricted to loopback and scene operations."""
import base64
import hashlib
import json
import time
import uuid


class OBSError(Exception):
    pass


def authentication(password, salt, challenge):
    def digest(value):
        return base64.b64encode(hashlib.sha256(value.encode("utf-8")).digest()).decode("ascii")
    return digest(digest(password + salt) + challenge)


def dial():
    # Optional dependency: dashboard and overlays still work without this.
    try:
        from websockets.sync.client import connect
    except ImportError:
        raise OBSError("OBS 연결 라이브러리를 설치하세요: pip install -r requirements-obs.txt") from None
    return connect("ws://127.0.0.1:4455", subprotocols=["obswebsocket.json"],
                   proxy=None, open_timeout=2, close_timeout=1, max_size=2**20)


class OBSClient:
    def __init__(self, factory=dial):
        self.factory = factory
        self.ws = None

    def close(self):
        ws, self.ws = self.ws, None
        if ws is not None:
            try:
                ws.close()
            except Exception:
                pass

    def _receive(self, opcode, request_id=None, request_type=None):
        deadline = time.monotonic() + 2
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise OBSError("OBS 응답 시간 초과")
            msg = json.loads(self.ws.recv(timeout=remaining))
            if not isinstance(msg, dict):
                raise OBSError("OBS 응답 형식 오류")
            if msg.get("op") == 5:  # Buffer save may precede the request response.
                event = msg.get("d") or {}
                if event.get("eventType") == "ReplayBufferSaved":
                    self.saved_path = event.get("eventData", {}).get("savedReplayPath")
                continue
            data = msg.get("d")
            if msg.get("op") != opcode or not isinstance(data, dict):
                raise OBSError("OBS 프로토콜 응답 오류")
            if request_id is not None and (data.get("requestId") != request_id or
                                           data.get("requestType") != request_type):
                raise OBSError("OBS 요청과 응답이 일치하지 않음")
            return data

    def open(self, password):
        self.close()
        try:
            self.ws = self.factory()
            hello = self._receive(0)
            if type(hello.get("rpcVersion")) is not int or hello["rpcVersion"] < 1:
                raise OBSError("OBS WebSocket 5.x 필요")
            auth = hello.get("authentication")
            # Do not encourage disabling OBS authentication.
            if not isinstance(auth, dict) or not password:
                raise OBSError("OBS 인증을 활성화하고 암호를 입력하세요")
            identify = {"rpcVersion": 1, "eventSubscriptions": 64,
                        "authentication": authentication(password, auth["salt"], auth["challenge"])}
            self.ws.send(json.dumps({"op": 1, "d": identify}))
            if self._receive(2).get("negotiatedRpcVersion") != 1:
                raise OBSError("RPC 버전 불일치")
            return self.scenes()
        except OBSError:
            self.close()
            raise
        except Exception:
            self.close()
            raise OBSError("OBS 연결 또는 인증 실패 — 실행 상태, 포트, 암호 확인") from None

    def _request(self, request, data=None):
        if self.ws is None:
            raise OBSError("OBS 연결 필요")
        request_id = uuid.uuid4().hex
        try:
            self.ws.send(json.dumps({"op": 6, "d": {"requestType": request,
                "requestId": request_id, "requestData": data or {}}}))
            result = self._receive(7, request_id, request)
            status = result["requestStatus"]
            if status.get("result") is not True:
                raise OBSError("OBS 요청 거부")
            response = result.get("responseData", {})
            if not isinstance(response, dict):
                raise OBSError("OBS 응답 형식 오류")
            return response
        except Exception:
            self.close()
            # Never repeat a mutation after an ambiguous response.
            raise OBSError("OBS 응답 실패 — 실제 장면을 확인하고 다시 연결하세요") from None

    def scenes(self):
        try:
            data = self._request("GetSceneList")
            names = [entry["sceneName"] for entry in data["scenes"]]
            current = data["currentProgramSceneName"]
            if not all(isinstance(name, str) and name for name in names) or current not in names:
                raise ValueError("invalid scene list")
            return {"scenes": names, "current": current}
        except OBSError:
            raise
        except Exception:
            self.close()
            raise OBSError("OBS 장면 목록 응답 오류") from None

    def switch(self, scene):
        # Recheck names just before mutation; no creation or other setting changes.
        before = self.scenes()
        if scene not in before["scenes"]:
            raise OBSError("선택된 장면이 현재 장면 목록에 없음")
        if before["current"] != scene:
            self._request("SetCurrentProgramScene", {"sceneName": scene})
        # OBS may report a transition in progress; do not claim success or retry.
        after = self.scenes()
        return after, after["current"] == scene
