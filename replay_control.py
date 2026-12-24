"""Manual control of an already open League replay via Riot's loopback API."""
from replay_wipe import OverlayTimeout
import http.client
import json
import math
import queue
import ssl
import threading
import tkinter as tk
from tkinter import ttk

KEYS = {"backspace": -15, "j": 15, "p": 0}


VIEW = {"o": ("interfaceScoreboard", "하단 점수판"),
        "u": ("interfaceTimeline", "시간 막대"),
        "n": ("interfaceNeutralTimers", "오브젝트 타이머"),
        "h": ("interfaceAll", "롤 HUD"),
        "f": ("fogOfWar", "전장의 안개")}
CAM = {"d": "자동", "s": "수동"}


def playback(body=None):
    return local_api("/replay/playback", body)


def render(body=None):
    return local_api("/replay/render", body)


def local_api(path, body):
    conn = http.client.HTTPSConnection("127.0.0.1", 2999, timeout=1,
                                       context=ssl._create_unverified_context())
    try:
        conn.request("GET" if body is None else "POST", path,
                     None if body is None else json.dumps(body),
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("unavailable")
        return json.loads(response.read(65536))
    finally:
        conn.close()


def seconds(data, key):
    v = data[key]
    if type(v) not in (int, float) or not math.isfinite(v) or v < 0:
        raise ValueError(key)
    return v


def command(key, api=playback, wipe=None):
    delta = KEYS[key]
    state = api()
    if not delta:
        if type(state["paused"]) is not bool:
            raise ValueError("paused")
        request = {"paused": not state["paused"]}
    else:
        target = max(0, seconds(state, "time") + delta)
        if "length" in state:
            target = min(target, seconds(state, "length"))
        request = {"time": target}
    covered = key == "backspace" and wipe is not None and wipe.begin()
    try:
        api(request)
    finally:
        if covered:
            wipe.end()
    return request


def observe(key, modes, api=render):
    state = api()
    if key in VIEW:
        field, label = VIEW[key]
        if type(state.get(field)) is not bool:
            return "현재 관전 환경에서 지원하지 않는 항목"
        value = not state[field]
        message = label + (" 켜짐" if value else " 꺼짐")
    else:
        field = "cameraMode"
        mode = state.get(field)
        if not isinstance(mode, str) or not mode:
            return "카메라 모드를 읽을 수 없습니다"
        if key.startswith("save_"):
            slot = key[-1]
            if modes.get("s" if slot == "d" else "d") == mode:
                return "두 모드 값이 같습니다 · 롤 창에서 카메라를 변경하세요"
            modes[slot] = mode
            return CAM[slot] + " 카메라 등록 완료"
        if key not in modes:
            return "롤 창에서 해당 모드를 선택한 뒤 제어판에서 등록하세요"
        value = modes[key]
        message = CAM[key] + " 카메라"
        if mode == value:
            return message
    api({field: value})
    return message if api().get(field) == value else "변경 미확인 · 롤 화면 확인"


class ReplayControls:
    def __init__(self, root, frame, state):
        self.root, self.state = root, state
        self.results = queue.Queue()
        self.busy = False
        self.held = set()
        self.status = tk.StringVar(value="열린 롤 리플레이 제어 · 입력란 밖에서 사용")
        ttk.Label(frame, textvariable=self.status).pack(anchor="w")
        row = ttk.Frame(frame)
        row.pack(fill="x")
        for key, title in (("backspace", "Backspace · 15초 뒤로"),
                           ("p", "P · 재생/정지"), ("j", "J · 15초 앞으로")):
            ttk.Button(row, text=title, command=lambda k=key: self.start(k)).pack(
                side="left", expand=True, fill="x")
        self.modes = {}
        for items in [[("d", "D 자동"), ("s", "S 수동"), ("save_d", "현재를 자동으로 등록"),
                       ("save_s", "현재를 수동으로 등록")],
                      [(k, k.upper()+" "+v[1]) for k, v in VIEW.items()]]:
            line = ttk.Frame(frame)
            line.pack(fill="x", pady=2)
            for key, label in items:
                ttk.Button(line, text=label, command=lambda k=key: self.start(k)).pack(
                    side="left", expand=True, fill="x")
        root.bind_all("<KeyPress>", self.press, add="+")
        root.bind_all("<KeyRelease>", lambda e: self.held.discard(e.keysym.lower()), add="+")
        root.bind_all("<FocusOut>", lambda e: self.held.clear(), add="+")

    def press(self, event):
        key = event.keysym.lower()
        if key not in (KEYS.keys() | VIEW.keys() | CAM.keys()) or event.state & 0x2000D or key in self.held:
            return
        if isinstance(event.widget, (tk.Entry, ttk.Entry, ttk.Combobox, tk.Text, tk.Spinbox)):
            return
        self.held.add(key)
        self.start(key)

    def start(self, key):
        if self.busy:
            return
        self.busy = True
        self.status.set("롤 제어 요청 중…")
        threading.Thread(target=self.run, args=(key,), daemon=True).start()
        self.root.after(50, self.finish)

    def run(self, key):
        try:
            if key not in KEYS:
                self.results.put(observe(key, self.modes))
                return
            result = command(key, wipe=self.state.wipe)
            if "time" in result:
                self.state.reset_samples()
                m, s = divmod(int(result["time"]), 60)
                msg = f"이동 요청 수락 · {m:02}:{s:02} · 수동 점수는 유지됩니다"
            else:
                msg = "일시정지 요청 수락" if result["paused"] else "재생 요청 수락"
        except OverlayTimeout:
            msg = "전환 효과 확인 실패 · 되감기 취소"
        except Exception:
            msg = "응답 확인 실패 · 롤 리플레이와 EnableReplayApi 설정 확인"
        self.results.put(msg)

    def finish(self):
        try:
            self.status.set(self.results.get_nowait())
        except queue.Empty:
            self.root.after(50, self.finish)
            return
        self.busy = False
