"""Read only mapped keys in the GUI thread while an operator window has focus."""
import ctypes
from ctypes import wintypes


class WindowKeys:
    def __init__(self):
        user = ctypes.WinDLL("user32")
        self.active = user.GetActiveWindow
        self.active.restype = wintypes.HWND
        self.foreground = user.GetForegroundWindow
        self.foreground.restype = wintypes.HWND
        self.ancestor = user.GetAncestor
        self.ancestor.argtypes = [wintypes.HWND, wintypes.UINT]
        self.ancestor.restype = wintypes.HWND
        self.state = user.GetKeyState
        self.state.argtypes = [ctypes.c_int]
        self.state.restype = ctypes.c_short
        self.reset()

    def reset(self):
        self.window = None
        self.previous = set()

    def read(self, hwnd, codes):
        top = self.ancestor(hwnd, 2)
        if not top or self.active() != top or self.foreground() != top:
            self.reset()
            return None
        down = {code for code in codes if self.state(code) & 0x8000}
        edges = down - self.previous if top == self.window else set()
        self.window, self.previous = top, down
        mods = sum(mask for code, mask in ((16, 1), (17, 4), (18, 8), (91, 16), (92, 32))
                   if self.state(code) & 0x8000)
        return sorted(edges), mods
