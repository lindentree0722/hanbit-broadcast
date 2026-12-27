"""Temporary OCR anchors, measured in game seconds. Never infer ownership."""
class ObjectiveClock:
    def __init__(self):
        self.last = None
        self.pending = {}
        self.locked = {}
        self.phase = None
        self.checked = -10

    def advance(self, now, blocked=False):
        if blocked or (self.last is not None and not 0 <= now-self.last <= 3):
            self.__init__()
        self.last = now
        self.locked = {k:v for k,v in self.locked.items()
                       if v[0] > now and now-v[1] <= 8}

    def skip(self, now):
        return (now-self.checked < 3 and self.phase in self.locked
                and 'dragon' in self.locked
                and min(self.locked[k][0] for k in ('dragon', self.phase)) > now+5)

    def sample(self, now, values):
        if values.get('pit'):
            self.phase = values['pit']
        if values.get('centered'):
            self.locked.pop('dragon', None)
            self.pending.pop('dragon', None)
        for key in ('dragon','baron','grubs','herald'):
            left = values.pop(key, None)
            if type(left) is not int or not 0 < left <= (360 if key=='dragon' else 1200):
                continue
            target = now+left
            prior, stamp = self.pending.get(key, (None, None))
            if prior is not None and stamp != now and now-stamp <= 5 and abs(prior-target)<=1:
                old = self.locked.get(key)
                if old and abs(old[0]-target)<=1:
                    target = old[0]
                self.locked[key] = target, now
                self.checked = now
            self.pending[key] = target, now
        return self.render(now, values)

    def render(self, now, values):
        for key,(target,_) in self.locked.items():
            values[key] = target-now
        if self.phase in self.locked:
            values['pit'] = self.phase
        return values
