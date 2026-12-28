"""Thread-safe scoreboard snapshots; one whole frame is accepted or rejected."""
import threading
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
        self._candidate = None
        self._now = clock
        self._generation = 0
        self._waiting = False
        self._hud = None
        self._last_lineup = None
        self._frame = None
        self._stamp = None
        self._manual = None
        self._hidden = False
        self._labels = DEFAULT_LABELS
        self._published = None
        self._draft_timer = self._draft_hover = None
        self._draft = ("",) * 20
        self._use_labels = False
        self.set_labels(labels)
        self._use_labels = tuple(labels) != DEFAULT_LABELS
        self._override = False

    def set_labels(self, labels, *, next_match=False):
        if len(labels) != 3 or any(not isinstance(v, str) or not v.strip()
                                    or len(v.strip()) > 64 for v in labels):
            raise ValueError("팀/경기명은 1~64자여야 합니다.")
        with self._lock:
            names = tuple(v.strip() for v in labels)
            if next_match:
                self._generation += 1
                self._waiting = True
                self._frame = self._stamp = self._candidate = None
                self._manual = self._hud = None
                self._mvp = (None,None)
            if next_match or names != self._labels:
                self._last_lineup = None
                self._draft_timer = self._draft_hover = None
                self._draft = ("",) * 20
                self._published = None
                self._override = True
            self._labels = names
            self._use_labels = True

    def draft_input(self):
        with self._lock:
            return self._labels, self._draft

    def clear_draft_timer(self):
        with self._lock:
            self._draft_timer = self._draft_hover = None

    def publish_draft(self, labels, slots, *, remaining=None, hover=None):
        """Blue picks, red picks, blue bans, red bans. Empty slots stay in place."""
        if len(slots) != 20 or any(not isinstance(v, str) or len(v.strip()) > 32 for v in slots):
            raise ValueError("챔피언 이름은 각 칸에 32자까지 입력하세요.")
        clean = tuple(v.strip() for v in slots)
        names = [v.casefold().replace(" ", "") for v in clean if v and v != "-"]
        if len(names) != len(set(names)):
            raise ValueError("중복 챔피언을 확인하세요.")
        with self._lock:
            if tuple(labels) != self._labels:
                raise ValueError("팀명이 바뀌었습니다. 밴픽 창을 다시 여세요.")
            self._draft_hover = (self._now(), hover) if hover and any(hover) else None
            self._draft_timer = (self._now(), remaining) if type(remaining) is int and 0 <= remaining <= 600000 else None
            self._draft = clean
            self._use_labels = True

    def last_lineup(self):
        with self._lock:
            return self._last_lineup

    def result_input(self):
        with self._lock:
            if self._published:
                blue, red = self._published["kills"]
                return self._labels, dict(blue_kills=blue, red_kills=red, clock=self._published["clock"])
            frame = self._manual or self._frame
            return self._labels, dict(frame) if frame else None

    def publish_result(self, labels, winner, frame, stats=None):
        frame = checked_frame(frame)
        if type(winner) is not int or winner not in (0, 1):
            raise ValueError("승리 팀을 선택하세요.")
        with self._lock:
            if tuple(labels) != self._labels:
                raise ValueError("팀명이 바뀌었습니다. 결과 창을 다시 여세요.")
            self._published = dict(winner=winner, clock=frame["clock"],
                                   kills=[frame["blue_kills"], frame["red_kills"]])
            if stats:
                self._published["stats"] = stats
            self._override = self._use_labels = True

    def clear_result(self):
        with self._lock:
            self._published = None
            self._override = True

    def mvp_context(self):
        with self._lock:
            return self._labels, self._published

    def choose_mvp(self, result, card):
        with self._lock:
            if not result or result is not self._published:
                return False
            self._mvp = (result, dict(card))
            return True

    def mvp_card(self, configured):
        with self._lock:
            match, card = getattr(self, '_mvp', (None,None))
            if match is not None and match is self._published:
                return card
            return None if self._override else configured

    def scene_data(self, data):
        """Apply runtime overrides only to the draft and result sources."""
        with self._lock:
            if self._use_labels:
                source = tuple(t["name"] for t in data["teams"]) + (data["stage"],)
                if source != self._labels:
                    data["result"] = None
                data["stage"] = self._labels[2]
                for team, name in zip(data["teams"], self._labels):
                    team["name"] = name
            if self._override:
                data["result"] = self._published
            data["draft"] = self._draft
            if self._draft_hover:
                stamp, hover = self._draft_hover
                if 0 <= self._now() - stamp < 1.5:
                    data["draftHover"] = hover
            if self._draft_timer:
                stamp, left = self._draft_timer
                age = self._now() - stamp
                if 0 <= age < 2:
                    data["draftMs"] = max(0, left - int(age*1000))
            return data

    def generation(self):
        with self._lock:
            return self._generation

    def accept(self, frame, generation, hud=None):
        frame = checked_frame(frame)
        with self._lock:
            if self._waiting or generation != self._generation:
                return False
            now = self._now()
            if self._frame is not None:
                jump = frame["clock"] - self._frame["clock"]
                if jump < 0 or jump > now - self._stamp + 2:
                    # A manual seek may change both the clock and the score.
                    # Hide the old timeline until two coherent samples agree.
                    previous = self._candidate
                    self._candidate = (frame, now)
                    if previous is None:
                        return False
                    prior, stamp = previous
                    if (now - stamp > 2 or frame["clock"] - prior["clock"] > now - stamp + 2
                            or any(frame[k] < prior[k] for k in FIELDS)):
                        return False
                elif any(frame[k] < self._frame[k] for k in FIELDS):
                    self._candidate = None
                    return False
            self._candidate = None
            self._frame, self._stamp = frame, now
            self._hud = hud
            if hud and hud.get('lineup'):
                self._last_lineup = hud['lineup']
            return True

    def set_manual(self, frame):
        frame = checked_frame(frame)
        with self._lock:
            self._manual = frame

    def reset_samples(self):
        """Forget the old timeline while preserving manual and hidden modes."""
        with self._lock:
            self._candidate = None
            self._last_lineup = None
            self._generation += 1
            self._frame = self._stamp = None

    def resume_auto(self):
        # Require a fresh response and discard requests already in flight.
        with self._lock:
            self._candidate = None
            self._last_lineup = None
            self._generation += 1
            self._waiting = False
            self._frame = self._stamp = self._manual = None

    def hide(self, hidden=True):
        with self._lock:
            self._hidden = bool(hidden)

    def snapshot(self, include_hud=False):
        with self._lock:
            age = None if self._stamp is None else self._now() - self._stamp
            fresh = self._candidate is None and age is not None and 0 <= age < 3
            mode = "manual" if self._manual is not None else "auto"
            frame = self._manual if mode == "manual" else self._frame if fresh else None
            visible = frame is not None and not self._hidden
            extra = dict(hud=self._hud if visible and mode == "auto" else None, generation=self._generation) if include_hud else {}
            return dict(**extra, waiting=self._waiting, mode=mode, hidden=self._hidden, fresh=fresh,
                        age=age, labels=list(self._labels),
                        frame=dict(frame) if frame is not None else None,
                        output=dict(frame, labels=list(self._labels)) if visible else None)
