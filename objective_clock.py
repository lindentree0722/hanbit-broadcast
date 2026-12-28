"""Temporary OCR anchors, measured in game seconds. Never infer ownership."""
class ObjectiveClock:
    def __init__(self):
        self.last = None
        self.pending = {}
        self.locked = {}
        self.phase = None
        self.verified = {}

    def advance(self, now, blocked=False):
        if blocked or (self.last is not None and not 0 <= now-self.last <= 3):
            self.__init__()
        self.last = now
        self.locked = {k:v for k,v in self.locked.items()
                       if v[0] > now and now-self.verified[k] <= 8}

    def skip(self, now):
        return (self.phase in self.locked
                and 'dragon' in self.locked
                and all(now-self.verified[k] < 3 and k not in self.pending
                        for k in ('dragon', self.phase))
                and min(self.locked[k][0] for k in ('dragon', self.phase)) > now+5)

    def sample(self, now, values):
        if values.get('pit'):
            self.phase = values['pit']
        if values.get('centered'):
            self.locked.pop('dragon', None)
            self.verified.pop('dragon', None)
            self.pending.pop('dragon', None)
        for key in ('dragon','baron','grubs','herald'):
            left = values.pop(key, None)
            if type(left) is not int or not 0 < left <= (360 if key=='dragon' else 1200):
                continue
            target = now+left
            # Compare at the same game second. A match is evidence of
            # freshness only, never a new countdown or correction candidate.
            old = self.locked.get(key)
            if old and abs(old[0]-target)<=1:
                self.verified[key] = now
                self.pending.pop(key, None)
                continue
            prior, stamp = self.pending.get(key, (None, None))
            if prior is not None and stamp != now and now-stamp <= 5 and abs(prior-target)<=1:
                self.locked[key] = target, now
                self.verified[key] = now
                self.pending.pop(key, None)
            else:
                self.pending[key] = target, now
        return self.render(now, values)

    def render(self, now, values):
        for key,(target,_) in self.locked.items():
            values[key] = target-now
        if self.phase in self.locked:
            values['pit'] = self.phase
        return values


ELEMENTS = ('Fire','Water','Earth','Air','Hextech','Chemtech')


def _drake_rows(api, observed, clock):
    # One elemental spawn cannot be killed twice within a few seconds.
    # Preserve API ownership and use OCR to fill a missing team or element.
    rows = []
    for source in (api, observed):
        for e in source:
            if e['at']>clock or e.get('element')=='Elder':
                continue
            match=next((r for r in rows if abs(r['at']-e['at'])<=15),None)
            if match is None:
                rows.append(dict(e))
            else:
                if match.get('side') is None:
                    match['side']=e.get('side')
                if match.get('element') not in ELEMENTS:
                    match['element']=e.get('element')
    return sorted(rows, key=lambda e: e['at'])


def merge_drakes(api, observed, clock):
    rows = _drake_rows(api, observed, clock)
    teams=[[],[]]
    for row in rows:
        side=row.get('side')
        if side in (0,1) and len(teams[side])<4:
            value=row.get('element')
            teams[side].append(value if value in ELEMENTS else 'drake')
    return teams


class LiveObjectives:
    """Retain confirmed live evidence across replay, never publish into the past."""
    def __init__(self):
        from threading import Lock
        self.lock = Lock()
        self.generation = -1

    def project(self, generation, now, hud, credits=()):
        with self.lock:
            if generation < self.generation:
                return hud
            if generation != self.generation:
                self.generation = generation
                self.first_done = False
                self.next_kind = None
                self.kind_time = -1
                self.candidate = None
                self.last = -1
                self.ends = {}
                self.teams = [[], []]
                self.buff = None
                self.baron = None
                self.observed = []
                self.api_rows = []
            if now < self.last:
                return hud
            self.last = now
            timers = dict(hud.get('timers') or {})
            vision = hud.get('vision') or {}
            teams = hud.get('dragons') or [[], []]
            # Keep sources separate so late API evidence supersedes OCR.
            # Operator credits stay outside both histories to allow undo.
            self.api_rows = _drake_rows(hud.get('drakeRows', []), self.api_rows, now)
            self.observed = _drake_rows(self.observed, hud.get('observedDrakes', []), now)
            valid=[row for row in credits if row['at']<=now]
            reconciled = bool(self.api_rows or self.observed)
            if reconciled:
                teams = merge_drakes(self.api_rows,self.observed,now)
            gained = any(len(a)>len(b) for a,b in zip(teams,self.teams))
            old_end = self.ends.get('용',0)
            countdown = timers.get('용') or vision.get('dragon')
            new_cycle = countdown and countdown>=290 and old_end<=now and now>=300
            if (gained and old_end<=now) or new_cycle or '장로' in timers:
                self.candidate = None
                self.next_kind = None
                self.ends.pop('용', None)
            self.teams = teams if reconciled else [max(a,b,key=len) for a,b in zip(teams,self.teams)]
            if '장로' in timers or vision.get('centered'):
                self.ends.pop('용', None)
            for title,key in [('용','dragon'),('바론','baron')]:
                left = timers.get(title) or vision.get(key)
                if left:
                    if self.ends.get(title) != now+left:
                        self.ends[title] = now+left
                elif self.ends.get(title,0)>now:
                    timers[title] = self.ends[title]-now
            result = dict(hud,timers=timers)
            # Keep the last verified side even if the next poll loses metadata.
            incoming=hud.get('baronBuff')
            at=hud.get('baronAt')
            if incoming:
                self.baron=dict(incoming)
            elif at is not None and (not self.baron or abs(at-self.baron['at'])>2):
                self.baron=dict(at=at)
            elif (not self.baron or now-self.baron['at']>=180) and now>=1200 and vision.get('pit')=='baron':
                # Six-minute respawn. Never infer the winning side from OCR.
                seconds=vision.get('baron')
                if isinstance(seconds,int) and 180<seconds<=360 and now+seconds-360>=1200:
                    self.baron=dict(at=now+seconds-360,estimated=True)
            if self.baron and 0<=now-self.baron['at']<180:
                result['baronAt']=self.baron['at']
                if 'side' in self.baron:
                    result['baronBuff']=dict(self.baron)
                elif self.baron.get('estimated'):
                    result['baronEstimated']=True
            if hud.get('elderBuff'):
                self.buff = dict(hud['elderBuff'])
            elif self.buff and 0 <= now-self.buff['at'] < 150:
                result['elderBuff'] = dict(self.buff)
            if gained or vision.get('firstDone') or (now>=300 and timers.get('용')):
                self.first_done = True
            if self.first_done:
                result['firstDone'] = True
            # Only the presentation layer holds an icon. Cached icons must
            # never be fed back into the OCR kill detector.
            kind = vision.get('kind')
            if '장로' in timers:
                result['vision'] = dict(vision,kind='Elder')
            else:
                if self.next_kind and now-max(self.kind_time,old_end)>8 and not countdown:
                    self.next_kind = self.candidate = None
                if kind and not (gained and vision.get('centered')):
                    if not self.next_kind or kind==self.next_kind:
                        self.next_kind, self.kind_time, self.candidate = kind, now, None
                    elif self.candidate and self.candidate[0]==kind and 0<now-self.candidate[1]<=4:
                        self.next_kind, self.kind_time, self.candidate = kind, now, None
                    elif not self.candidate or self.candidate[0]!=kind or now-self.candidate[1]>4:
                        self.candidate = kind, now
                if self.next_kind:
                    result['vision'] = dict(vision,kind=self.next_kind)
                elif gained and vision.get('centered'):
                    result['vision'] = dict(vision)
                    result['vision'].pop('kind',None)
            if self.api_rows:
                result['drakeRows'] = self.api_rows
            if self.observed:
                result['observedDrakes'] = self.observed
            if valid:
                result['dragons'] = merge_drakes(self.api_rows,self.observed+valid,now)
                result['firstDone'] = True
            elif any(self.teams):
                result['dragons'] = self.teams
            return result


def at_tick(values, sampled, now):
    aligned = dict(values)
    for key in ('dragon', 'baron', 'herald', 'grubs'):
        if type(values.get(key)) is int:
            aligned[key] = max(0, values[key]+sampled-now) or None
    return aligned
