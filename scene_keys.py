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
        self.testing = tk.BooleanVar(root, False)
        self.status = tk.StringVar(root, "단축키 준비")
        self.tag = "HanbitOperatorKeys"
        root.bind_class(self.tag, "<KeyPress>", self.press)
        root.bind_class(self.tag, "<KeyRelease>", self.release)
        root.bind_class(self.tag, "<FocusOut>", lambda e: self.held.clear())
        root.bind_class(self.tag, "<FocusIn>", self.focus)
        root.bind_class(self.tag, "<Button-1>", self.click)

    def toolbar(self, parent):
        bar = ttk.Frame(parent)
        ttk.Button(bar, text="단축키 모드", command=lambda: parent.winfo_toplevel().focus_set()).pack(side="left")
        ttk.Checkbutton(bar, text="입력 테스트", variable=self.testing,
                        command=self.mode).pack(side="left", padx=8)
        ttk.Label(bar, textvariable=self.status).pack(side="left")
        return bar

    def mode(self):
        self.status.set("테스트 중 · 명령 전송 안 함" if self.testing.get() else "단축키 준비")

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
        mods = event.state & 0x2000D
        mvp = mods == 5 and key in ("5", "percent")
        if not mvp and (mods or key not in REPLAY and key not in set(SCENE_KEYS.lower())):
            return
        if key in self.held:
            return "break"
        self.held.add(key)
        label = "Ctrl+Shift+5" if mvp else key.upper()
        scene = mvp or key in SCENE_KEYS.lower()
        if self.testing.get():
            self.status.set("테스트 · " + label + (" → OBS" if scene else " → 롤"))
        elif scene:
            self.status.set(label + " 입력 · OBS 장면 제어")
            self.scene(4 if mvp else SCENE_KEYS.index(label))
        else:
            self.status.set(label + " 입력 · 롤 제어")
            self.replay(key)
        return "break"
