"""OBS controls on a separate window; all I/O runs off the Tk event loop."""
import queue
import time
from scene_keys import SCENE_KEYS
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from obs_control import OBSClient, OBSError

from obs_setup import NAMES, SLOTS, setup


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
                    elif action == "setup":
                        result = setup(client)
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
    def __init__(self, parent, keys):
        self.win = tk.Toplevel(parent)
        self.win.title("Hanbit Broadcast — OBS 장면 제어")
        self.win.geometry("660x520")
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
            key = SCENE_KEYS[i-1] if i <= 4 else "Ctrl+Shift+5"
            ttk.Label(pane, text=f"{label} · {key}").grid(row=i+2, column=0, sticky="w", pady=4)
            var = tk.StringVar()
            combo = ttk.Combobox(pane, textvariable=var, state="readonly")
            combo.grid(row=i+2, column=1, sticky="ew", padx=8)
            combo.bind("<<ComboboxSelected>>", lambda e: self.win.after_idle(self.win.focus_set))
            button = ttk.Button(pane, text="장면 전환", command=lambda index=i-1: self.switch(index))
            button.grid(row=i+2, column=2, sticky="ew")
            self.slots.append(var)
            self.combos.append(combo)
            self.buttons.append(button)
        keys.toolbar(pane).grid(row=10, columnspan=3, sticky="ew", pady=6)
        self.setup_button = ttk.Button(pane, text="한빛제 장면·UI 추가 및 키 연결", command=self.prepare)
        self.setup_button.grid(row=8, columnspan=3, sticky="ew", pady=8)
        ttk.Label(pane, text="밴픽·경기 장면은 OBS에서 캡처를 UI 아래에 추가하세요.\nQWER은 제어판에서만 동작합니다. 입력 후 빈 곳을 클릭하세요.").grid(
            row=9, columnspan=3, sticky="w")
        self.pending_key = None
        self.action = None
        keys.install(self.win)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()

    def prepare(self):
        if not self.connected or self.busy:
            return
        if messagebox.askyesno("한빛제 장면 추가",
                "현재 OBS 장면 모음에 한빛제 장면 5개와 브라우저 소스를 추가하고 키를 연결할까요?\n"
                "기존 장면은 보존합니다. 실제 송출은 시작하지 않습니다.", parent=self.win):
            if self.submit("setup"):
                self.status.set("한빛제 장면 구성 중…")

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
            self.pending_key = None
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
        if not self.connected:
            self.status.set("OBS 연결 후 장면을 선택하세요")
        elif self.busy and self.action == "poll":
            self.pending_key = (index, time.monotonic())
        else:
            self.switch(index)

    def update_widgets(self):
        self.setup_button.configure(state="normal" if self.connected and not self.busy else "disabled")
        self.connect_button.configure(state="disabled" if self.busy else "normal")
        for button, combo in zip(self.buttons, self.combos):
            button.configure(state="normal" if self.connected and not self.busy else "disabled")
            combo.configure(state="readonly" if self.connected and not self.busy else "disabled")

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
                self.pending_key = None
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
                if action in ("connect", "setup"):
                    for name, var in zip(NAMES, self.slots):
                        if name in self.names and (action == "setup" or not var.get()):
                            var.set(name)
                    self.win.focus_set()
                self.current.set("현재 송출 장면: " + result["current"])
                if action != "poll":
                    self.status.set("OBS 연결됨" if confirmed else "전환 확인 안 됨 — OBS 화면 직접 확인")
                if action == "setup":
                    self.status.set("한빛제 장면 연결 완료 · Q를 눌러 대기 화면 확인")
                elif action == "connect" and not all(v.get() for v in self.slots[:4]):
                    self.status.set(f"OBS 연결됨 · 장면 {len(self.names)}개 · 장면 지정 또는 한빛제 장면 추가 필요")
            self.poll_at = time.monotonic() + 2
        if self.pending_key and not self.busy:
            index, stamp = self.pending_key
            self.pending_key = None
            if self.connected and time.monotonic() - stamp < .6:
                self.switch(index)
        self.update_widgets()
        if self.connected and not self.busy and time.monotonic() >= self.poll_at:
            self.submit("poll")
        self.win.after(100, self.refresh)

    def close(self):
        # In-flight requests cannot be undone; no pending command is retried.
        self.pending_key = None
        self.closed = True
        self.password.set("")
        self.worker.close()
        self.win.destroy()
