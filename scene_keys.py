"""Windows scene keys. Dedicated message queue, no keyboard hooks."""
import ctypes
from ctypes import wintypes
import queue
import sys
import threading
import time


class SceneKeys:
    def __init__(self):
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)

    def run(self):
        if sys.platform != "win32":
            self.events.put(("error", "전역 키는 Windows에서 지원됩니다."))
            return
        self.listen(ctypes.windll.user32)

    def listen(self, user):
        registered = []
        try:
            for index in range(4):
                # MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT
                if not user.RegisterHotKey(None, index+1, 0x4006, ord("1")+index):
                    self.events.put(("error", f"Ctrl+Shift+{index+1} 등록 실패 · 전역 키 전체 해제"))
                    return
                registered.append(index+1)
            self.events.put(("ready", None))
            msg = wintypes.MSG()
            while not self.stop.wait(.025):
                if user.PeekMessageW(ctypes.byref(msg), None, 0x312, 0x312, 1):
                    if msg.wParam in registered:
                        self.events.put(("key", (msg.wParam-1, time.monotonic())))
        except Exception:
            self.events.put(("error", "전역 키 오류 · OBS 장면 목록 사용"))
        finally:
            for key in registered:
                user.UnregisterHotKey(None, key)

    def close(self):
        self.stop.set()
        self.thread.join(.2)
