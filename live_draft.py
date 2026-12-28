"""Read confirmed LCU actions off the UI thread. Only Tk commits results."""
from queue import SimpleQueue
from threading import Thread
from draft_probe import snapshot
from local_client import read, Unavailable


class DraftReader:
    def __init__(self, request=read):
        self.request = request
        self.names = {}
        self.side_note = ""

    def sample(self):
        self.side_note = ''
        data = self.request('draft')
        if not isinstance(data, dict):
            raise Unavailable('밴픽 세션 형식 오류')
        groups = [data.get(k) or [] for k in ('myTeam','theirTeam')]
        if any(not isinstance(g,list) for g in groups):
            raise Unavailable('팀 목록 형식 오류')
        counts = f'팀 목록 {len(groups[0])}/{len(groups[1])}명'
        try:
            rows = []
            for group in groups:
                for player in group:
                    side = player.get('team')
                    if side in (None,0,'0') or player.get('teamId') in (100,200,'100','200'):
                        side = player.get('teamId',side)
                    side = {'100':100,'200':200,'0':0,'1':1,'2':2,
                            'BLUE':100,'RED':200,'ORDER':100,'CHAOS':200}.get(side,side)
                    rows.append(dict(player,team=side))
            codes = {p['team'] for p in rows}
            summary = ','.join(sorted(str(v) if type(v) is int and 0<=v<=999 else '?' for v in codes))
            counts += ' · 팀 코드 ' + summary
            # Smaller lobbies can number both teams consecutively from zero.
            if codes in ({1,2},{0,1}):
                cells = {code: [] for code in codes}
                for player in rows:
                    cell = player['cellId']
                    if type(cell) is not int or not 0 <= cell < 10:
                        raise ValueError('선수 슬롯 범위 오류')
                    cells[player['team']].append(cell)
                first, second = sorted(codes, key=lambda code:min(cells[code]))
                if max(cells[first]) < 5 <= min(cells[second]):
                    mapping = {first:100, second:200}
                elif codes == {1,2} and (max(cells[first]+cells[second])<5 or min(cells[first])>=5 or
                       sorted(p['cellId'] for p in rows)==list(range(len(rows)))):
                    mapping = {1:100, 2:200}
                    self.side_note = ' · 1 블루 / 2 레드 확인'
                else:
                    raise ValueError('팀 코드와 슬롯 불일치')
                for player in rows:
                    player['team'] = mapping[player['team']]
            if {p['team'] for p in rows} == {100,200}:
                groups = [[p for p in rows if p['team']==side] for side in (100,200)]
            elif not all(groups):
                if (len(rows)==10 and all(not p['team'] for p in rows)
                      and {p['cellId'] for p in rows}==set(range(10))):
                    groups = [[p for p in sorted(rows,key=lambda r:r['cellId']) if p['cellId']//5==side] for side in (0,1)]
                else:
                    raise Unavailable(f'양 팀 구분 불가 · {counts}')
            else:
                split = len(groups[0])
                groups = [rows[:split],rows[split:]]
            actions = data.get('actions')
            if not isinstance(actions,list):
                raise Unavailable(f'픽·밴 액션 목록 없음 · {counts}')
            if actions and all(isinstance(a,dict) for a in actions):
                actions = [actions]
            previews = {}
            slots, left = snapshot(dict(data,myTeam=groups[0],theirTeam=groups[1],actions=actions),
                                   previews=previews)
        except ValueError as exc:
            raise Unavailable(f'{str(exc) or "확정 픽·밴 검증 실패"} · {counts}') from None
        except (KeyError, TypeError, AttributeError, IndexError):
            raise Unavailable(f'선수 슬롯 또는 액션 구조 오류 · {counts}') from None
        ids = {v for v in slots if type(v) is int}
        if ids - self.names.keys():
            catalog = self.request('champions')
            if not isinstance(catalog,list):
                raise Unavailable('챔피언 목록 형식 오류')
            self.names = {c['id']: c['name'] for c in catalog if isinstance(c,dict)
                          and type(c.get('id')) is int and c['id'] > 0
                          and isinstance(c.get('name'),str) and c['name'].strip()}
            if ids - self.names.keys():
                raise Unavailable('챔피언 목록에 확정 ID 누락')
        values = tuple(self.names[v] if type(v) is int else v or '' for v in slots)
        hover = tuple(str(previews[i]) if i in previews and not slots[i] and previews[i] not in ids
                      else '' for i in range(10))
        return values, left, hover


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
            result = '밴픽 대기' if str(exc) == 'draft HTTP 404' else str(exc)
        except (ValueError, KeyError, TypeError, AttributeError, IndexError):
            result = '밴픽 응답 형식 오류'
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
        values, left, hover = result
        # A partial response or a remade lobby must not erase confirmed actions.
        changed = any(old and (not new or (i >= 10 and old != new))
                      for i,(old,new) in enumerate(zip(self.previous,values)))
        lost = any(set(self.previous[i:i+5]) - {''} - set(values[i:i+5]) for i in (0,5))
        if changed or lost:
            self.state.clear_draft_timer()
            self.status = '기존 확정 내역과 불일치 · 재경기라면 밴픽 초기화'
            return
        try:
            self.state.publish_draft(self.labels, values, remaining=left, hover=hover)
        except ValueError:
            self.state.clear_draft_timer()
            self.status = '밴픽 검증 실패 · 마지막 밴픽 유지'
            return
        self.previous = values
        self.status = f'자동 수신 중 · 픽 {sum(map(bool,values[:10]))} · 밴 {sum(map(bool,values[10:]))}'
        self.status += getattr(self.reader, 'side_note', '')

    def tick(self, root):
        if self.busy and not self.queue.empty():
            self.busy = False
            self.apply(*self.queue.get())
        if self.token and not self.busy:
            self.busy = True
            Thread(target=self.fetch, args=(self.token,), daemon=True).start()
        root.after(500, self.tick, root)
