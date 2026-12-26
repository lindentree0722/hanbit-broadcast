"""Manual control of an already open League replay via Riot's loopback API."""
from replay_wipe import OverlayTimeout
from live_cursor import LiveCursor
from camera_watch import open_watch
from spectator_selection import Selection, SLOTS, LABELS
import http.client
import json
import math
import queue
import ssl
import threading
import time
import sys
import tkinter as tk
from tkinter import ttk

KEYS = {"backspace": -15, "j": 15, "p": 0}


VIEW = {"o": ("interfaceScoreboard", "하단 점수판"),
        "u": ("interfaceTimeline", "시간 막대"),
        "n": ("interfaceNeutralTimers", "오브젝트 타이머"),
        "h": ("interfaceAll", "롤 HUD"),
        "f": ("fogOfWar", "전장의 안개")}
CAM = {"d": "자동", "s": "수동"}
PLAYER_KEYS = frozenset(SLOTS)


def playback(body=None):
    return local_api("/replay/playback", body)


def render(body=None):
    return local_api("/replay/render", body)


def local_api(path, body=None):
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


def replay_pid(api=None):
    pid = (api or local_api)("/replay/game").get("processID")
    if type(pid) is not int or not 0 < pid <= 0xffffffff:
        raise ValueError("invalid session")
    return pid


def seconds(data, key):
    v = data[key]
    if type(v) not in (int, float) or not math.isfinite(v) or v < 0:
        raise ValueError(key)
    return v


def seek_log(message):
    if sys.stdout is not None:
        try:
            print("[Hanbit seek] " + message, flush=True)
        except (OSError, UnicodeError):
            pass


def tracked_playback(body=None):
    if body is None:
        seek_log("GET playback")
        state = playback()
        seek_log(f"time={seconds(state, 'time'):.2f} seeking={state.get('seeking') is True}")
        return state
    seek_log(f"POST target={seconds(body, 'time'):.2f}")
    response = playback(body)
    seek_log("POST accepted")
    return response


class SeekPending(Exception):
    pass


def confirm_seek(pid, target, read, current_pid, wait=time.sleep):
    # Only re-read the timeline. Never repeat a POST on ambiguous responses.
    for delay in (0.1, 0.15, 0.25, 0.4, 0.5, 0.6):
        wait(delay)
        state = read()
        if current_pid() != pid:
            raise SeekPending("경기 변경 · 예약 취소")
        if not state.get("seeking") and abs(seconds(state, "time") - target) <= 3:
            return
    raise SeekPending(f"이동 미확인 · 목표 {target:.1f}초 / 실제 {seconds(state, 'time'):.1f}초")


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
    if key == "backspace":
        seek_log("overlay confirmed" if covered else "direct seek")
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
        self.status = tk.StringVar(value="열린 롤 리플레이 제어 · 입력란 밖에서 사용")
        status_row = ttk.Frame(frame)
        status_row.pack(fill="x")
        self.direct = tk.BooleanVar(root, False)
        ttk.Checkbutton(status_row, text="효과 없이 되감기", variable=self.direct).pack(side="right")
        ttk.Label(status_row, textvariable=self.status, wraplength=455).pack(side="left")
        row = ttk.Frame(frame)
        row.pack(fill="x")
        for key, title in (("backspace", "Backspace · 15초 뒤로"),
                           ("p", "P · 재생/정지"), ("j", "J · 15초 앞으로")):
            ttk.Button(row, text=title, command=lambda k=key: self.start(k)).pack(
                side="left", expand=True, fill="x")
        self.modes = {}
        self.camera_pid = None
        self.cursor = LiveCursor()
        self.pending = []
        self.completed_pid = None
        ttk.Button(row, text="Enter · 라이브 복귀", command=lambda: self.start("return")).pack(
            side="left", expand=True, fill="x")
        camera_row = ttk.Frame(frame)
        camera_row.pack(fill="x")
        self.selection = Selection()
        picker = ttk.Combobox(camera_row, values=LABELS, state="readonly", width=10)
        picker.current(0)
        picker.pack(side="left")
        def register():
            self.root.focus_set()
            self.start("register:" + SLOTS[picker.current()])
        ttk.Button(camera_row, text="현재 선택 등록", command=register).pack(side="left")
        for action, title in (("attach", "추적 실험"), ("restore_attach", "추적 복원")):
            ttk.Button(camera_row, text=title, command=lambda k=action: self.start(k)).pack(side="left")
        ttk.Button(camera_row, text="카메라 변화 기록", command=lambda: open_watch(
            self, replay_pid, render)).pack(side="right")
        for items in [[("space", "Space 자동"), ("s", "S 수동"), ("save_d", "현재를 자동으로 등록"),
                       ("save_s", "현재를 수동으로 등록")],
                      [(k, k.upper()+" "+v[1]) for k, v in VIEW.items()]]:
            line = ttk.Frame(frame)
            line.pack(fill="x", pady=2)
            for key, label in items:
                ttk.Button(line, text=label, command=lambda k=key: self.start(k)).pack(
                    side="left", expand=True, fill="x")

    def start(self, key, expected_pid=None):
        if key in ("backspace", "return"):
            seek_log(f"input={key} busy={self.busy}")
        if self.busy:
            previous = self.pending[-1] if self.pending else self.active
            if len(self.pending) < 2 and (previous, key) in (("return", "backspace"), ("backspace", "return")):
                self.pending.append(key)
                self.status.set("복귀 후 되감기 예약" if key == "backspace" else "되감기 후 복귀 예약")
            return
        self.skip_wipe = self.direct.get()
        self.expected_pid = expected_pid
        self.completed_pid = None
        self.active = key
        self.busy = True
        self.status.set("롤 제어 요청 중…")
        threading.Thread(target=self.run, args=(key,), daemon=True).start()
        self.root.after(50, self.finish)

    def run(self, key):
        try:
            if key in ("attach", "restore_attach"):
                self.results.put(self.selection.attachment(key == "attach", replay_pid, render))
                return
            if key in PLAYER_KEYS or key.startswith("register:"):
                self.results.put(self.selection.perform(key, replay_pid, render))
                return
            if key == "space":
                key = "d"
            if key in ("backspace", "return"):
                seek_log("GET game")
                pid = replay_pid()
                seek_log("session ready")
                if getattr(self, "expected_pid", None) not in (None, pid):
                    raise SeekPending("경기 변경 · 예약 취소")
                if key == "backspace":
                    wipe = None if getattr(self, "skip_wipe", False) else self.state.wipe
                    seek_log("effect disabled" if wipe is None else "effect enabled")
                    result = self.cursor.rewind(pid, tracked_playback, wipe, command)
                else:
                    result = self.cursor.restore(pid, tracked_playback, seconds,
                        lambda target: confirm_seek(pid, target, tracked_playback, replay_pid))
                    if result is None:
                        self.results.put("이 경기에서 제어판으로 되감은 기록이 없습니다")
                        return
            elif key not in KEYS:
                if key in CAM or key.startswith("save_"):
                    pid = replay_pid()
                    if pid != self.camera_pid:
                        self.modes.clear()
                        self.camera_pid = pid
                self.results.put(observe(key, self.modes))
                return
            else:
                result = command(key, wipe=self.state.wipe)
            if "time" in result:
                if key == "backspace":
                    confirm_seek(pid, result["time"], tracked_playback, replay_pid)
                self.state.reset_samples()
                if key in ("backspace", "return"):
                    self.completed_pid = pid
                m, s = divmod(int(result["time"]), 60)
                msg = ("라이브 추정 위치 · " if key == "return" else "") + f"이동 요청 수락 · {m:02}:{s:02} · 수동 점수는 유지됩니다"
            else:
                msg = "일시정지 요청 수락" if result["paused"] else "재생 요청 수락"
        except SeekPending as exc:
            self.state.reset_samples()
            msg = str(exc)
        except OverlayTimeout:
            seek_log("overlay timeout, no POST")
            msg = "전환 확인 실패 · 효과 없이 되감기 체크 후 재시도"
        except Exception as exc:
            if key in ("backspace", "return"):
                msg = "시간 제어 실패 · " + type(exc).__name__
            else:
                msg = "응답 확인 실패 · 롤 리플레이와 EnableReplayApi 설정 확인"
        if key in ("backspace", "return"):
            seek_log(msg)
        self.results.put(msg)

    def finish(self):
        try:
            self.status.set(self.results.get_nowait())
        except queue.Empty:
            self.root.after(50, self.finish)
            return
        self.busy = False
        if self.completed_pid is None:
            self.pending.clear()
        elif self.pending:
            self.start(self.pending.pop(0), self.completed_pid)
