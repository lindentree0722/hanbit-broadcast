"""One-shot OBS overlay cue. No HTTP endpoint can initiate a seek."""
import secrets
import threading
import time


class OverlayTimeout(Exception):
    pass


class ReplayWipe:
    def __init__(self):
        self.lock = threading.Lock()
        self.covered = threading.Event()
        self.token = None
        self.last_seen = float("-inf")

    def poll(self):
        with self.lock:
            self.last_seen = time.monotonic()
            return self.token

    def acknowledge(self, token):
        with self.lock:
            if not self.token or token != self.token:
                return False
            self.covered.set()
            return True

    def begin(self):
        with self.lock:
            if time.monotonic() - self.last_seen > 1:
                return False  # standalone replay, no browser source
            self.covered.clear()
            self.token = secrets.token_hex(16)
        if not self.covered.wait(1.3):
            self.end()
            raise OverlayTimeout()
        return True

    def end(self):
        with self.lock:
            self.token = None
