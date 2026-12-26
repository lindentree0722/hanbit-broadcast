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
        return data["time"], data.get("seeking") is True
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
        self.cue = None
        self.last_jump = -math.inf

    def enable(self, enabled):
        with self.lock:
            self.enabled = enabled
            self.clear()

    def sample(self, position, seeking=False, source="replay"):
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
                self.commit("REPLAY", now)
            elif self.anchor:
                start, at = self.anchor
                # Estimate the original 1x timeline. A partial skip is not a return.
                if position >= start + now - at - 1.5 and not seeking:
                    self.anchor = None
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

    def snapshot(self):
        with self.lock:
            now = self.clock()
            if not self.last or now - self.last[1] > 2:
                return {"replay": False, "cue": None}
            cue = None
            if self.cue:
                serial, label, start = self.cue
                if now - start < 1.2:
                    cue = dict(id=serial, label=label, age=round((now-start)*1000))
            return {"replay": self.anchor is not None, "cue": cue}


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
