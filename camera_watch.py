"""Read-only Replay API monitor. Keep only camera mode and attachment in memory."""
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk


def snapshot(data):
    mode = data.get("cameraMode")
    attached = data.get("cameraAttached")
    return (mode if isinstance(mode, str) and mode.strip() else None,
            attached if type(attached) is bool else None)


class CameraHistory:
    def __init__(self):
        self.rows = []
        self.last = object()
        self.pid = None

    def record(self, stamp, pid, state):
        if pid is not None and pid != self.pid:
            self.rows.clear()
            self.pid = pid
            self.last = object()
        if self.last == state:
            return
        self.last = state
        if state is None:
            line = "연결 확인 중"
        else:
            mode, attached = state
            flag = {True: "true", False: "false", None: "미제공"}[attached]
            line = f"{mode or '미제공'}    ·    attached={flag}"
        self.rows.append(f"{stamp}    {line}")
        self.rows = self.rows[-40:]


def open_watch(panel, get_pid, get_render):
    previous = getattr(panel, "watch", None)
    if previous is not None and previous.winfo_exists():
        previous.lift()
        return
    win = panel.watch = tk.Toplevel(panel.root)
    win.title("카메라 변화 기록 · 읽기 전용")
    history = CameraHistory()
    result = queue.Queue()
    ttk.Label(win, text="롤 창에서 D → S → 1 → 2 → 1 순서로 2초씩 선택해 줘.").pack(padx=12, pady=8)
    status = tk.StringVar(value="연결 확인 중")
    ttk.Label(win, textvariable=status).pack()
    box = tk.Listbox(win, width=64, height=12)
    box.pack(fill="both", expand=True, padx=12, pady=8)

    def copy():
        if history.rows:
            win.clipboard_clear()
            win.clipboard_append("\n".join(history.rows))

    ttk.Button(win, text="변화 기록 복사", command=copy).pack(pady=6)

    def read():
        try:
            pid = get_pid()
            state = snapshot(get_render())
            if get_pid() != pid:
                raise ValueError("session changed")
            result.put((pid, state))
        except Exception:
            result.put((None, None))

    def poll():
        threading.Thread(target=read, daemon=True).start()
        win.after(60, receive)

    def receive():
        try:
            pid, state = result.get_nowait()
        except queue.Empty:
            win.after(60, receive)
            return
        stamp = time.strftime("%H:%M:%S")
        before = history.last
        old_pid = history.pid
        history.record(stamp, pid, state)
        status.set(stamp + (" · 조회 중 · 값이 바뀔 때만 기록" if state is not None else " · API 연결 확인 중"))
        if old_pid != history.pid or before != state:
            box.delete(0, tk.END)
            for row in history.rows:
                box.insert(tk.END, row)
            box.yview_moveto(1)
        win.after(450, poll)

    poll()
