"""Thread-safe scoreboard snapshots; one whole frame is accepted or rejected."""
import threading
from replay_wipe import ReplayWipe
import time

FIELDS = {"clock": 86400, "blue_kills": 999, "red_kills": 999}
DEFAULT_LABELS = ("BLUE", "RED", "한빛제 결승")


def checked_frame(frame):
    if set(frame) != set(FIELDS):
        raise ValueError("complete scoreboard required")
    if any(type(frame[k]) is not int or not 0 <= frame[k] <= limit
           for k, limit in FIELDS.items()):
        raise ValueError("invalid scoreboard value")
    return dict(frame)


class BroadcastState:
    def __init__(self, labels=DEFAULT_LABELS, clock=time.monotonic):
        self._lock = threading.Lock()
        self.wipe = ReplayWipe()
        self._now = clock
        self._generation = 0
        self._frame = None
        self._stamp = None
        self._manual = None
        self._hidden = False
        self._labels = DEFAULT_LABELS
        self.set_labels(labels)

    def set_labels(self, labels):
        if len(labels) != 3 or any(not isinstance(v, str) or not v.strip()
                                    or len(v.strip()) > 64 for v in labels):
            raise ValueError("팀/경기명은 1~64자여야 합니다.")
        with self._lock:
            self._labels = tuple(v.strip() for v in labels)

    def generation(self):
        with self._lock:
            return self._generation

    def accept(self, frame, generation):
        frame = checked_frame(frame)
        with self._lock:
            if generation != self._generation:
                return False
            now = self._now()
            if self._frame is not None:
                delta = now - self._stamp
                if any(frame[k] < self._frame[k] for k in FIELDS):
                    return False
                if frame["clock"] - self._frame["clock"] > delta + 2:
                    return False
            self._frame, self._stamp = frame, now
            return True

    def set_manual(self, frame):
        frame = checked_frame(frame)
        with self._lock:
            self._manual = frame

    def reset_samples(self):
        """Forget the old timeline while preserving manual and hidden modes."""
        with self._lock:
            self._generation += 1
            self._frame = self._stamp = None

    def resume_auto(self):
        # Require a fresh response and discard requests already in flight.
        with self._lock:
            self._generation += 1
            self._frame = self._stamp = self._manual = None

    def hide(self, hidden=True):
        with self._lock:
            self._hidden = bool(hidden)

    def snapshot(self):
        with self._lock:
            age = None if self._stamp is None else self._now() - self._stamp
            fresh = age is not None and 0 <= age < 3
            mode = "manual" if self._manual is not None else "auto"
            frame = self._manual if mode == "manual" else self._frame if fresh else None
            visible = frame is not None and not self._hidden
            return dict(mode=mode, hidden=self._hidden, fresh=fresh,
                        age=age, labels=list(self._labels),
                        frame=dict(frame) if frame is not None else None,
                        output=dict(frame, labels=list(self._labels)) if visible else None)
