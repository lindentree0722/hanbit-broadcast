"""One Tk bindtag for both operator windows. No global hotkeys."""
import sys
import tkinter as tk
from tkinter import ttk

SCENE_KEYS = "QWER"
REPLAY = set("12345opjunhfsd") | {"space", "return", "backspace"} | {
    "f" + str(n) for n in range(1, 6)}
EDIT = (tk.Entry, ttk.Entry, ttk.Combobox, tk.Text, tk.Spinbox, ttk.Spinbox)
VK = {ord(c): c.lower() for c in "QWEROPJUNHFSD12345"}
VK.update({112 + i: f"f{i+1}" for i in range(5)})
VK.update({97 + i: str(i + 1) for i in range(5)})
VK.update({8: "backspace", 13: "return", 32: "space"})


def key_name(event, windows):
    if windows and event.keycode in VK:
        return VK[event.keycode]
    name = event.keysym.lower()
    return "return" if name == "kp_enter" else name.removeprefix("kp_")


class OperatorKeys:
    def __init__(self, root, scene, replay):
        self.scene, self.replay = scene, replay
        self.windows = sys.platform == "win32"
        self.held = set()
        self.root = root
        self.native = None
        self.activity = tk.StringVar(root, "TK")
        if self.windows:
            from win_panel_keys import WindowKeys
            try:
                self.native = WindowKeys()
            except (AttributeError, OSError):
                self.activity.set("TK · Windows 초기화 실패")
            else:
                root.after(20, self.poll)
        self.testing = tk.BooleanVar(root, False)
        self.status = tk.StringVar(root, "단축키 준비")
        self.last_activity = ""
        self.tag = "HanbitOperatorKeys"
        root.bind_class(self.tag, "<KeyPress>", self.press)
        root.bind_class(self.tag, "<KeyRelease>", self.release)
        root.bind_class(self.tag, "<FocusOut>", lambda e: self.held.clear())
        root.bind_class(self.tag, "<FocusIn>", self.focus)
        root.bind_class(self.tag, "<Button-1>", self.click)

    def toolbar(self, parent):
        bar = ttk.Frame(parent)
        ttk.Button(bar, text="단축키 모드", command=lambda: self.activate(parent)).pack(side="left")
        ttk.Label(bar, textvariable=self.activity).pack(side="left", padx=5)
        ttk.Checkbutton(bar, text="입력 테스트", variable=self.testing,
                        command=self.mode).pack(side="left", padx=8)
        ttk.Label(bar, textvariable=self.status).pack(side="left")
        return bar

    def activate(self, parent):
        parent.winfo_toplevel().focus_set()
        self.mode()

    def poll(self):
        try:
            self.read_window()
            if self.activity.get() != self.last_activity:
                self.last_activity = self.activity.get()
                if self.testing.get():
                    self.log(self.last_activity)
        except (tk.TclError, KeyError, OSError):
            self.native.reset()
            self.activity.set("WIN · 창 확인 중")
        finally:
            self.root.after(16, self.poll)

    def read_window(self):
        widget = self.root.focus_get()
        if widget is None or self.tag not in widget.bindtags() or self.root.grab_current():
            self.native.reset()
            self.activity.set("WIN · 비활성")
            return
        if isinstance(widget, EDIT):
            self.native.reset()
            self.activity.set("WIN · 편집")
            return
        result = self.native.read(widget.winfo_toplevel().winfo_id(), VK)
        if result is None:
            self.activity.set("WIN · 비활성")
            return
        self.activity.set("WIN · 활성")
        edges, mods = result
        for code in edges:
            self.route(VK[code], mods)

    @staticmethod
    def log(message):
        if sys.stdout is not None:
            try:
                print("[Hanbit] " + message, flush=True)
            except (OSError, UnicodeError):
                pass

    def mode(self):
        self.status.set("테스트 중 · 명령 전송 안 함" if self.testing.get() else "단축키 준비")
        if self.testing.get():
            self.log(self.activity.get() + " · 테스트 시작")

    def focus(self, event):
        if isinstance(event.widget, EDIT):
            self.status.set("입력 중 · Esc로 단축키 복귀")
        elif self.status.get().startswith("입력 중"):
            self.mode()

    def click(self, event):
        if not isinstance(event.widget, EDIT):
            event.widget.winfo_toplevel().focus_set()

    def install(self, window):
        def visit(widget):
            if widget is not window and isinstance(widget, tk.Toplevel):
                return
            tags = widget.bindtags()
            if self.tag not in tags:
                widget.bindtags((self.tag,) + tags)
            for child in widget.winfo_children():
                visit(child)
        visit(window)
        window.after_idle(window.focus_set)

    def release(self, event):
        self.held.discard(key_name(event, self.windows))

    def press(self, event):
        if isinstance(event.widget, EDIT):
            if event.keysym == "Escape":
                event.widget.winfo_toplevel().focus_set()
                return "break"
            return
        key = key_name(event, self.windows)
        if getattr(self, "native", None) is not None:
            # The Windows reader owns dispatch. Block focused button activation.
            if key in ("space", "return"):
                return "break"
            return
        mods = event.state & 0x2000D
        return self.route(key, mods, True)

    def route(self, key, mods, repeat_guard=False):
        mvp = mods == 5 and key in ("5", "percent")
        if not mvp and (mods or key not in REPLAY and key not in set(SCENE_KEYS.lower())):
            return
        if repeat_guard:
            if key in self.held:
                return "break"
            self.held.add(key)
        label = "Ctrl+Shift+5" if mvp else key.upper()
        scene = mvp or key in SCENE_KEYS.lower()
        if self.testing.get():
            message = "테스트 · " + label + (" → OBS" if scene else " → 롤")
            self.status.set(message)
            self.log(message)
        elif scene:
            self.status.set(label + " 입력 · OBS 장면 제어")
            self.scene(4 if mvp else SCENE_KEYS.index(label))
        else:
            self.status.set(label + " 입력 · 롤 제어")
            self.replay(key)
        return "break"
