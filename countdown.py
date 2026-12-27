"""Local waiting scene clock. Only panel actions persist state."""
import json
import math
import re
import threading
import time
from datetime import datetime


def parse_time(value, target=False, now=None):
    match = re.fullmatch(r'([0-9]{1,2}):([0-5][0-9])', value.strip())
    if not match:
        raise ValueError('시각은 HH:MM, 기간은 MM:SS로 입력하세요.')
    a, b = map(int, match.groups())
    if not target:
        if not a and not b:
            raise ValueError('1초 이상 입력하세요.')
        return a*60+b
    if a > 23:
        raise ValueError('시간은 00~23으로 입력하세요.')
    now = now or datetime.now()
    at = now.replace(hour=a, minute=b, second=0, microsecond=0)
    if at <= now:
        raise ValueError('이미 지난 시각입니다. 오늘 중 남은 시각을 입력하거나 남은 시간을 사용하세요.')
    return at.timestamp()


class CountdownManager:
    def __init__(self, path=None, clock=time.time):
        self.path, self.clock = path, clock
        self.lock = threading.Lock()
        self.state = dict(status='idle', target_at=None, remaining_seconds=0,
                          visible=True, version=0)
        if path is not None:
            try:
                saved = json.loads(path.read_text(encoding='utf8'))
                if (isinstance(saved, dict) and saved.keys() == self.state.keys()
                        and saved['status'] in ('idle','running','paused','finished','delayed')
                        and type(saved['visible']) is bool and type(saved['version']) is int
                        and type(saved['remaining_seconds']) is int
                        and 0 <= saved['remaining_seconds'] <= 86400
                        and (saved['target_at'] is None if saved['status'] != 'running'
                             else type(saved['target_at']) in (float,int)
                             and 0 < saved['target_at'] <= clock()+86400)):
                    self.state = saved
            except (ValueError, OSError):
                pass

    def _current(self, now):
        s = self.state.copy()
        if s['status'] == 'running':
            s['remaining_seconds'] = max(0, math.ceil(s['target_at']-now))
            if not s['remaining_seconds']:
                s.update(status='finished', target_at=None)
        return s

    def snapshot(self):
        with self.lock:
            now = self.clock()
            s = self._current(now)
            label = {'delayed':'경기 준비 중입니다', 'finished':'잠시 후 경기가 시작됩니다',
                     'paused':'카운트다운 일시정지', 'idle':'시간 미정'}.get(s['status'],'경기 시작까지')
            return dict(s, label=label, server_at=now)

    def change(self, action, value=None):
        with self.lock:
            now = self.clock()
            s = self._current(now)
            status, left = s['status'], s['remaining_seconds']
            if action == 'toggle':
                s['visible'] = not s['visible']
            elif action in ('reset','delay'):
                s.update(status='idle' if action=='reset' else 'delayed',
                         remaining_seconds=0, target_at=None, visible=True)
            elif action == 'pause' and status == 'running':
                s.update(status='paused', target_at=None)
            elif action == 'resume' and status == 'paused':
                s.update(status='running', target_at=now+left)
            elif action in ('start','target','adjust'):
                if action == 'adjust':
                    if status not in ('running','paused','finished'):
                        raise ValueError('먼저 시간을 설정하세요.')
                    deadline = (s['target_at'] or now+left)+value
                else:
                    deadline = value if action == 'target' else now+value
                    if deadline <= now:
                        raise ValueError('시작 시간을 다시 확인하세요.')
                    s['visible'] = True
                left = max(0, math.ceil(deadline-now))
                if left > 86400:
                    raise ValueError('24시간 이내로 설정하세요.')
                running = left and not (action == 'adjust' and status == 'paused')
                s.update(remaining_seconds=left, target_at=deadline if running else None,
                         status='running' if running else 'paused' if left else 'finished')
            else:
                raise ValueError('현재 상태에서는 사용할 수 없습니다.')
            s['version'] += 1
            if self.path is not None:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                tmp = self.path.with_suffix('.tmp')
                tmp.write_text(json.dumps(s), encoding='utf8')
                tmp.replace(self.path)
            self.state = s
