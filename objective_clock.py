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


class LiveObjectives:
    """Retain confirmed live evidence across replay, never publish into the past."""
    def __init__(self):
        from threading import Lock
        self.lock = Lock()
        self.generation = -1

    def project(self, generation, now, hud):
        with self.lock:
            if generation < self.generation:
                return hud
            if generation != self.generation:
                self.generation = generation
                self.first_done = False
                self.next_kind = None
                self.last = -1
                self.ends = {}
                self.teams = [[], []]
            if now < self.last:
                return hud
            self.last = now
            timers = dict(hud.get('timers') or {})
            vision = hud.get('vision') or {}
            teams = hud.get('dragons') or [[], []]
            gained = any(len(a)>len(b) for a,b in zip(teams,self.teams))
            if gained and self.ends.get('용',0)<=now:
                self.next_kind = None
                self.ends.pop('용', None)
            self.teams = [max(a,b,key=len) for a,b in zip(teams,self.teams)]
            if '장로' in timers or vision.get('centered'):
                self.ends.pop('용', None)
            for title,key in [('용','dragon'),('바론','baron')]:
                left = timers.get(title) or vision.get(key)
                if left:
                    self.ends[title] = now+left
                elif self.ends.get(title,0)>now:
                    timers[title] = self.ends[title]-now
            result = dict(hud,timers=timers)
            if gained or vision.get('firstDone') or (now>=300 and timers.get('용')):
                self.first_done = True
            if self.first_done:
                result['firstDone'] = True
                if vision.get('kind') and (vision.get('dragon') or timers.get('용')):
                    self.next_kind = vision['kind']
                if self.next_kind and timers.get('용') and not vision.get('centered'):
                    result['vision'] = dict(vision,kind=self.next_kind)
            if any(self.teams):
                result['dragons'] = self.teams
            return result


def at_tick(values, sampled, now):
    aligned = dict(values)
    for key in ('dragon', 'baron', 'herald', 'grubs'):
        if type(values.get(key)) is int:
            aligned[key] = max(0, values[key]+sampled-now) or None
    return aligned
