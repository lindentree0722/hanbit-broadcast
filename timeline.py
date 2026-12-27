"""Passive observation only. Never send input or modify League playback."""
import http.client
import json
import math
import ssl
import threading
import time


def playback():
    conn = http.client.HTTPSConnection("127.0.0.1", 2999, timeout=.45,
                                       context=ssl._create_unverified_context())
    try:
        conn.request("GET", "/replay/playback")
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("playback unavailable")
        data = json.loads(response.read(8192))
        sample = (data["time"], data.get("seeking") is True)
        length = data.get("length")
        if type(length) in (int, float) and 0 < length <= 86400:
            return (*sample, "replay", length)
        return sample
    finally:
        conn.close()


class Timeline:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.Lock()
        self.serial = 0
        self.enabled = True
        self.clear()

    def clear(self):
        self.source = None
        self.last = self.anchor = self.early = None
        self.was_seeking = False
        self.rewinds = 0
        self.distance = 0
        self.pending_return = None
        self.last_length = self.edge_gap = None
        self.cue = None
        self.last_jump = -math.inf

    def enable(self, enabled):
        with self.lock:
            self.enabled = enabled
            self.clear()

    def sample(self, position, seeking=False, source="replay", length=None):
        if type(position) not in (int, float) or not math.isfinite(position) or not 0 <= position <= 86400:
            raise ValueError("invalid timeline")
        with self.lock:
            if not self.enabled:
                return
            now = self.clock()
            if self.last and now - self.last[1] > 2:
                self.clear()
            if source == "game" and self.source == "replay":
                return
            if self.source != source:
                self.source = source
                self.last = None
                self.early = None
            previous_length, self.last_length = self.last_length, length
            previous = self.last
            self.last = (position, now)
            rising = seeking and not self.was_seeking
            self.was_seeking = seeking
            if previous is None:
                return
            old, stamp = previous
            backward = old - position >= 5
            if rising and not backward and position - old < 2 and now - self.last_jump > 1.3:
                # Seeking alone reveals no direction. Cover with neutral branding.
                self.early = now
                self.trigger("SEEK", now)
            if backward:
                if self.anchor is None:
                    self.anchor = (old, stamp)
                    self.rewinds = 0
                    self.distance = 0
                    # Only use the available playback boundary if we started
                    # close to it. File duration is not a live clock.
                    self.edge_gap = (previous_length - old if previous_length is not None
                                     and 0 <= previous_length - old <= 5 else None)
                self.rewinds += 1
                self.distance += old - position
                self.pending_return = None
                self.commit("REPLAY", now)
            elif self.anchor:
                start, at = self.anchor
                # Wall time alone drifts while the observer buffers or pauses.
                # Track discontinuities, never count normal 1x playback as a seek.
                jump = position - old - (now - stamp)
                if jump >= 2:
                    self.distance = max(0, self.distance - (position - old))
                    if (self.distance <= 2 or self.rewinds == 1) and position >= start - 2:
                        self.pending_return = now
                near_edge = (self.edge_gap is not None and length is not None
                             and length >= start and position >= start - 1
                             and 0 <= length - position <= self.edge_gap + 1)
                caught_up = position >= start + now - at - 1.5
                if (near_edge or caught_up) and self.pending_return is None:
                    self.pending_return = now
                if self.pending_return is not None and (not seeking or now - self.pending_return >= .75):
                    self.anchor = self.pending_return = None
                    self.distance = 0
                    self.commit("LIVE", now)
            if self.early is not None and now - self.early > 1.25:
                self.early = None

    def trigger(self, label, now):
        self.serial += 1
        self.cue = (self.serial, label, now)

    def commit(self, label, now):
        early = self.early is not None and now - self.early < 1.1
        if early:
            self.cue = (self.serial, label, self.early)
        else:
            self.trigger(label, now)
        lead = round((now-self.early)*1000) if early else 0
        self.early = None
        self.last_jump = now
        try:
            print(f"[Hanbit] {label} source={self.source} seeking_lead={lead}ms", flush=True)
        except (OSError, ValueError):
            pass

    def snapshot(self, include_position=False):
        with self.lock:
            now = self.clock()
            if not self.last or now - self.last[1] > 2:
                return {"replay": False, "cue": None}
            cue = None
            if self.cue:
                serial, label, start = self.cue
                if now - start < 1.2:
                    cue = dict(id=serial, label=label, age=round((now-start)*1000))
            state = {"replay": self.anchor is not None, "cue": cue}
            if include_position:
                state["position"] = self.last[0]
            return state


def monitor(timeline, stop, read=playback):
    while not stop.is_set():
        delay = .08
        try:
            if timeline.enabled:
                timeline.sample(*read())
            else:
                delay = .5
        except (OSError, ValueError, KeyError, TypeError, AttributeError, http.client.HTTPException):
            delay = 1
        stop.wait(delay)
