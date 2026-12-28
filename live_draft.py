"""Read confirmed LCU actions off the UI thread. Only Tk commits results."""
from queue import SimpleQueue
from threading import Thread
from draft_probe import snapshot
from local_client import read, Unavailable


class DraftReader:
    def __init__(self, request=read):
        self.request = request
        self.names = {}

    def sample(self):
        data = self.request('draft')
        # Some feeds may group observers' visible players in a single list.
        # Split only on explicit side IDs, never on array order.
        if not data.get('myTeam') or not data.get('theirTeam'):
            rows = data.get('myTeam') or data.get('theirTeam') or []
            if {p.get('team') for p in rows} != {100, 200}:
                raise ValueError
            data = dict(data, myTeam=[p for p in rows if p['team']==100],
                        theirTeam=[p for p in rows if p['team']==200])
        slots, left = snapshot(data)
        ids = {v for v in slots if type(v) is int}
        if ids - self.names.keys():
            self.names = {c['id']: c['name'] for c in self.request('champions')
                          if type(c.get('id')) is int and c['id'] > 0}
        values = tuple(self.names[v] if type(v) is int else v or '' for v in slots)
        if any(not isinstance(v,str) or not v.strip() for v in (self.names[i] for i in ids)):
            raise ValueError
        return values, left


class LiveDraft:
    def __init__(self, state, reader=None):
        self.state = state
        self.reader = reader or DraftReader()
        self.queue = SimpleQueue()
        self.token = None
        self.status = '수동 모드'
        self.busy = False

    def pause(self):
        self.token = None
        self.state.clear_draft_timer()
        self.status = '수동 모드 · 마지막 밴픽 유지'

    def start(self):
        self.token = object()
        self.labels, self.previous = self.state.draft_input()
        self.status = '양 팀 밴픽 수신 대기'

    def fetch(self, token):
        try:
            result = self.reader.sample()
        except Unavailable as exc:
            result = '밴픽 대기' if 'HTTP 404' in str(exc) else str(exc)
        except (ValueError, KeyError, TypeError, AttributeError, IndexError):
            result = '양 팀 정보 또는 챔피언 목록 확인 필요'
        self.queue.put((token, result))

    def apply(self, token, result):
        if token is not self.token or token is None:
            return
        if self.state.draft_input() != (self.labels, self.previous):
            self.pause()
            return
        if isinstance(result, str):
            self.state.clear_draft_timer()
            self.status = result + ' · 마지막 밴픽 유지'
            return
        values, left = result
        # A partial response or a remade lobby must not erase confirmed actions.
        changed = any(old and (not new or (i >= 10 and old != new))
                      for i,(old,new) in enumerate(zip(self.previous,values)))
        lost = any(set(self.previous[i:i+5]) - {''} - set(values[i:i+5]) for i in (0,5))
        if changed or lost:
            self.state.clear_draft_timer()
            self.status = '기존 확정 내역과 불일치 · 재경기라면 밴픽 초기화'
            return
        try:
            self.state.publish_draft(self.labels, values, remaining=left)
        except ValueError:
            self.state.clear_draft_timer()
            self.status = '밴픽 검증 실패 · 마지막 밴픽 유지'
            return
        self.previous = values
        self.status = f'자동 수신 중 · 픽 {sum(map(bool,values[:10]))} · 밴 {sum(map(bool,values[10:]))}'

    def tick(self, root):
        if self.busy and not self.queue.empty():
            self.busy = False
            self.apply(*self.queue.get())
        if self.token and not self.busy:
            self.busy = True
            Thread(target=self.fetch, args=(self.token,), daemon=True).start()
        root.after(500, self.tick, root)
