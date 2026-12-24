"""OBS controls on a separate window; all I/O runs off the Tk event loop."""
import queue
import time
from scene_keys import SceneKeys
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from obs_control import OBSClient, OBSError

SLOTS = ("대기", "밴픽", "경기", "결과", "MVP")


class OBSWorker:
    def __init__(self):
        self.jobs = queue.Queue(maxsize=1)
        self.results = queue.Queue()
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        client = OBSClient()
        try:
            while not self.stop.is_set():
                try:
                    action, value = self.jobs.get(timeout=.2)
                except queue.Empty:
                    continue
                if self.stop.is_set():
                    break
                try:
                    if action == "connect":
                        result = client.open(value)
                    elif action == "switch":
                        result = client.switch(value)
                    elif action == "poll":
                        result = client.scenes()
                    else:
                        raise OBSError("지원하지 않는 명령")
                    self.results.put((action, result, None))
                except Exception as e:
                    client.close()
                    self.results.put((action, None, str(e) if isinstance(e, OBSError) else "OBS 연결 오류"))
                finally:
                    value = None
        finally:
            client.close()

    def close(self):
        self.stop.set()


class OBSPanel:
    def __init__(self, parent):
        self.win = tk.Toplevel(parent)
        self.win.title("Hanbit Broadcast — OBS 장면 제어")
        self.win.geometry("630x480")
        self.win.minsize(570, 440)
        self.worker = OBSWorker()
        self.busy = self.connected = False
        self.names = []
        self.poll_at = 0
        self.closed = False
        pane = ttk.Frame(self.win, padding=16)
        pane.pack(fill="both", expand=True)
        pane.columnconfigure(1, weight=1)
        self.password = tk.StringVar()
        self.status = tk.StringVar(value="연결되지 않음 · 127.0.0.1:4455")
        self.current = tk.StringVar(value="현재 송출 장면: —")
        ttk.Label(pane, text="OBS WebSocket 암호").grid(row=0, column=0, sticky="w")
        ttk.Entry(pane, textvariable=self.password, show="*").grid(row=0, column=1, sticky="ew", padx=8)
        self.connect_button = ttk.Button(pane, text="연결 / 재연결", command=self.connect)
        self.connect_button.grid(row=0, column=2)
        ttk.Label(pane, textvariable=self.status, wraplength=550).grid(row=1, columnspan=3, sticky="w", pady=8)
        ttk.Label(pane, textvariable=self.current, font=("Segoe UI", 13, "bold")).grid(row=2, columnspan=3, sticky="w", pady=8)
        self.slots = []
        self.buttons = []
        self.combos = []
        for i, label in enumerate(SLOTS, start=1):
            ttk.Label(pane, text=f"{label} · Ctrl+Shift+{i}").grid(row=i+2, column=0, sticky="w", pady=4)
            var = tk.StringVar()
            combo = ttk.Combobox(pane, textvariable=var, state="readonly")
            combo.grid(row=i+2, column=1, sticky="ew", padx=8)
            button = ttk.Button(pane, text="송출", command=lambda index=i-1: self.switch(index))
            button.grid(row=i+2, column=2, sticky="ew")
            self.slots.append(var)
            self.combos.append(combo)
            self.buttons.append(button)
            # Foreground panel only; avoid stealing game/OBS global hotkeys.
            self.win.bind(f"<Control-Shift-KeyPress-{i}>", lambda event, index=i-1: self.shortcut(index))
        self.win.bind("<Control-Shift-KeyPress-exclam>", lambda e: self.shortcut(0))
        self.win.bind("<Control-Shift-KeyPress-at>", lambda e: self.shortcut(1))
        self.win.bind("<Control-Shift-KeyPress-numbersign>", lambda e: self.shortcut(2))
        self.win.bind("<Control-Shift-KeyPress-dollar>", lambda e: self.shortcut(3))
        self.win.bind("<Control-Shift-KeyPress-percent>", lambda e: self.shortcut(4))
        ttk.Label(pane, text="비상: OBS 자체 장면 단축키 또는 장면 목록을 사용하세요.\n이 창은 송출 시작/종료나 OBS 설정을 변경하지 않습니다.", wraplength=550).grid(
            row=8, columnspan=3, sticky="w", pady=(18, 0))
        self.keys = None
        self.pending_key = None
        self.action = None
        self.key_button = ttk.Button(pane, text="전역 키 켜기", command=self.toggle_keys)
        self.key_button.grid(row=9, column=0, pady=10)
        self.key_status = tk.StringVar(value="창 내부 단축키만 사용")
        ttk.Label(pane, textvariable=self.key_status).grid(row=9, column=1, columnspan=2, sticky="w")
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()

    def disable_keys(self, reason="창 내부 단축키만 사용"):
        if self.keys:
            self.keys.close()
            self.keys = None
        self.pending_key = None
        self.key_button.configure(text="전역 키 켜기")
        self.key_status.set(reason)

    def toggle_keys(self):
        if self.keys:
            self.disable_keys()
            return
        names = [v.get() for v in self.slots[:4]]
        if not self.connected or len(set(names)) != 4 or not all(n in self.names for n in names):
            self.key_status.set("연결 후 서로 다른 장면 4개를 지정하세요.")
            return
        self.keys = SceneKeys()
        self.key_button.configure(text="전역 키 끄기")
        self.key_status.set("등록 중…")
        self.keys.thread.start()

    def check_keys(self):
        while self.keys:
            try:
                kind, value = self.keys.events.get_nowait()
            except queue.Empty:
                break
            if kind == "error":
                self.disable_keys(value)
            elif kind == "ready":
                self.key_status.set("전역 Ctrl+Shift+1~4 활성화")
            elif kind == "key":
                index, stamp = value
                if self.connected and not isinstance(self.win.focus_get(), (tk.Entry, ttk.Entry)):
                    if not self.busy or self.action == "poll":
                        self.pending_key = (index, stamp)
        if self.pending_key and not self.busy:
            index, stamp = self.pending_key
            self.pending_key = None
            if self.connected and time.monotonic() - stamp < .6:
                self.switch(index)
            else:
                self.key_status.set("입력 지연으로 취소 · 장면 확인 후 다시 누르세요")

    def submit(self, action, value=None):
        if self.busy or self.closed:
            return False
        self.action = action
        self.busy = True
        self.worker.jobs.put_nowait((action, value))
        self.update_widgets()
        return True

    def connect(self):
        if not self.password.get():
            messagebox.showinfo("OBS 연결", "OBS WebSocket 암호를 입력하세요.", parent=self.win)
            return
        if self.submit("connect", self.password.get()):
            self.disable_keys()
            self.connected = False
            self.password.set("")
            self.status.set("연결 중…")
            self.current.set("현재 송출 장면: —")

    def switch(self, index):
        if not self.connected or self.busy:
            return
        scene = self.slots[index].get()
        if scene not in self.names:
            messagebox.showinfo("장면 지정", "먼저 OBS 장면을 지정하세요.", parent=self.win)
            return
        if self.submit("switch", scene):
            self.status.set("전환 요청 중…")

    def shortcut(self, index):
        if self.keys and index < 4:
            return "break"
        # Do not send a scene command while typing a password.
        if not isinstance(self.win.focus_get(), (ttk.Entry, tk.Entry, ttk.Combobox)):
            self.switch(index)
        return "break"

    def update_widgets(self):
        self.connect_button.configure(state="disabled" if self.busy else "normal")
        for button, combo in zip(self.buttons, self.combos):
            button.configure(state="normal" if self.connected and not self.busy else "disabled")
            combo.configure(state="readonly" if self.connected and not self.busy and not self.keys else "disabled")

    def refresh(self):
        if self.closed:
            return
        try:
            action, result, error = self.worker.results.get_nowait()
        except queue.Empty:
            pass
        else:
            self.busy = False
            if error:
                self.disable_keys()
                self.connected = False
                self.names = []
                self.status.set(error)
                self.current.set("현재 송출 장면: 확인 불가")
            else:
                self.connected = True
                confirmed = True
                if action == "switch":
                    result, confirmed = result
                self.names = result["scenes"]
                for combo, var in zip(self.combos, self.slots):
                    combo.configure(values=self.names)
                    if var.get() not in self.names:
                        var.set("")
                if self.keys and any(not v.get() for v in self.slots[:4]):
                    self.disable_keys("장면 변경으로 전역 키 해제")
                self.current.set("현재 송출 장면: " + result["current"])
                if action != "poll":
                    self.status.set("OBS 연결됨" if confirmed else "전환 확인 안 됨 — OBS 화면 직접 확인")
            self.poll_at = time.monotonic() + 2
        self.check_keys()
        self.update_widgets()
        if self.connected and not self.busy and time.monotonic() >= self.poll_at:
            self.submit("poll")
        self.win.after(100, self.refresh)

    def close(self):
        # In-flight requests cannot be undone; no pending command is retried.
        self.disable_keys()
        self.closed = True
        self.password.set("")
        self.worker.close()
        self.win.destroy()
