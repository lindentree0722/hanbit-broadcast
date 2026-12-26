"""Track the original 1x spectator timeline without seeking to a file's end."""
import time


class LiveCursor:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.anchor = None

    def rewind(self, pid, api, wipe, seek):
        state = api()
        stamp = self.clock()
        request = seek("backspace", lambda body=None: state if body is None else api(body), wipe)
        if not self.anchor or self.anchor[0] != pid:
            self.anchor = (pid, state["time"], stamp)
        return request

    def restore(self, pid, api, seconds, confirm=None):
        if not self.anchor or self.anchor[0] != pid:
            return None
        _, start, stamp = self.anchor
        state = api()
        target = start + self.clock() - stamp
        if "length" in state:
            target = min(target, seconds(state, "length"))
        target = max(seconds(state, "time"), target)
        request = dict(time=target, paused=False, speed=1.0)
        api(request)
        if confirm is not None:
            confirm(target)
        self.anchor = None
        return request
