"""Single, operator-requested spectator shortcuts to the replay window only."""
import ctypes
from ctypes import wintypes
import sys

PLAYERS = {str(i): str(i) for i in range(1, 6)}
PLAYERS.update({f"f{i}": k for i, k in enumerate("QWERT", 1)})


def player_view(key, api, deliver):
    native = {"space": "D", "s": "S"}.get(key) or PLAYERS[key]
    pid = api("/replay/game").get("processID")
    if type(pid) is not int or not 0 < pid <= 0xffffffff:
        raise ValueError("invalid replay PID")
    if type(api("/replay/playback").get("paused")) is not bool:
        raise ValueError("playback unavailable")
    deliver(pid, native)
    if key in ("space", "s"):
        return ("자동" if key == "space" else "수동") + " 카메라 요청 · 롤 화면 확인"
    return ("레드" if key.startswith("f") else "블루") + key[-1] + " 시점 요청 · 롤 화면 확인"


def send_player(pid, key):
    if sys.platform != "win32" or key not in (*PLAYERS.values(), "D", "S"):
        raise ValueError("Windows required")
    user = ctypes.WinDLL("user32", use_last_error=True)
    windows = []
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.IsWindowVisible.argtypes = [wintypes.HWND]
    user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

    def matches(hwnd):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        return owner.value == pid and user.IsWindowVisible(hwnd)

    @callback
    def visit(hwnd, unused):
        if matches(hwnd):
            windows.append(hwnd)
        return True

    user.EnumWindows(visit, 0)
    if len(windows) != 1 or not matches(windows[0]):
        raise ValueError("no unique replay window")
    vk = ord(key)
    flags = 1 | (user.MapVirtualKeyW(vk, 0) << 16)
    for event, bits in ((0x100, flags), (0x101, flags | 0xc0000000)):
        if not user.PostMessageW(windows[0], event, vk, bits):
            raise OSError("window did not accept command")
