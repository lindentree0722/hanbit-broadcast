"""Opt-in observer-only experiment: read local LiveEvents TCP, never write game config.

No raw packets, player identifiers, external relays or credentials are retained.
Times are sampled from the observer clock, not claimed to be server timestamps.
"""
import codecs
import json
import re
import socket
import time

PORT = 34243
EVENTS = {'onneutralminionkill', 'onkilldragon_spectator',
          'onkillriftherald_spectator', 'onkillworm_spectator'}
TYPES = ('Fire', 'Water', 'Earth', 'Air', 'Hextech', 'Chemtech', 'Elder')
TEAM = {'order': 'ORDER', 'chaos': 'CHAOS'}
MAX_BUFFER = 65536


class Decoder:
    """Bounded incremental decoder for adjacent or newline-separated JSON objects."""
    def __init__(self):
        self.utf8 = codecs.getincrementaldecoder('utf8')(errors='replace')
        self.buf = ''
        self.depth = 0
        self.string = self.escape = False

    def feed(self, chunk):
        out = []
        for c in self.utf8.decode(chunk):
            if not self.depth:
                if c == '{':
                    self.buf, self.depth = c, 1
                continue
            self.buf += c
            if self.string:
                if self.escape:
                    self.escape = False
                elif c == '\\':
                    self.escape = True
                elif c == '"':
                    self.string = False
            elif c == '"':
                self.string = True
            elif c == '{':
                self.depth += 1
            elif c == '}':
                self.depth -= 1
                if not self.depth:
                    try:
                        out.append(json.loads(self.buf))
                    except ValueError:
                        pass
                    self.buf = ''
            if len(self.buf) > MAX_BUFFER:
                self.buf, self.depth = '', 0
                self.string = self.escape = False
        return out


def spectator_only(data):
    active = data.get('activePlayer')
    # Require explicit observer evidence. Ambiguous payloads do not opt in.
    return isinstance(active, dict) and bool(active.get('error')) and not any(
        active.get(k) for k in ('summonerName', 'riotId', 'riotIdGameName'))


def convert(ev, at):
    if not isinstance(ev, dict) or str(ev.get('eventname', '')).lower() not in EVENTS:
        return None
    team = TEAM.get(str(ev.get('sourceTeam', '')).lower())
    monster = re.match(r'^SRU_(Dragon_(\w+)|Baron|RiftHerald|Horde)', str(ev.get('other', '')), re.I)
    if not team or not monster:
        return None
    name = monster[1].lower()
    row = dict(EventTime=at, KillerTeam=team, liveEstimated=True)
    if name.startswith('dragon'):
        kind = next((k for k in TYPES if monster[2].lower().startswith(k.lower())), None)
        if not kind:
            return None
        row.update(EventName='DragonKill', DragonType=kind)
    else:
        row['EventName'] = {'baron':'BaronKill', 'riftherald':'HeraldKill', 'horde':'HordeKill'}[name]
    if name == 'horde':
        # Without an individual ID, simultaneous kills cannot be distinguished
        # from duplicate notifications. Leave them to API or manual correction.
        ident = ev.get('otherID')
        if type(ident) not in (int, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', str(ident)):
            return None
        row['MonsterID'] = str(ident)
    return row


def supplement(events, live, data, tolerance=3, audit=None):
    """Prefer API times. Match individual kills one-to-one, not by event family."""
    from spectator import team_lookup, player_for
    lookup = team_lookup(data)
    if audit is not None:
        audit.update(matched=0, conflicts=0, supplemented=0, filled=0, maxDelta=0)
    result = list(events)
    used = set()
    added = False
    for row in sorted(live, key=lambda r:r['EventTime']):
        candidates = []
        for i, entry in enumerate(events):
            if i in used or entry.get('EventName') != row['EventName']:
                continue
            delta = abs(entry['EventTime'] - row['EventTime'])
            # Single-spawn objectives cannot be separate kills so close together.
            window = tolerance if row['EventName']=='HordeKill' else max(15,tolerance)
            if delta > window:
                continue
            if row['EventName'] == 'DragonKill' and entry.get('DragonType') != row['DragonType']:
                # Two incompatible dragon types within seconds cannot both be
                # correct. API has an exact timestamp; do not invent a kill.
                candidates.append((delta, i, False))
                continue
            player = player_for(lookup, entry.get('KillerName',''))
            team = player['team'] if player else entry.get('KillerTeam')
            team = {100:'ORDER', 200:'CHAOS'}.get(team, team) if isinstance(team,(str,int)) else None
            compatible = team not in TEAM.values() or team == row['KillerTeam']
            if compatible or row['EventName'] != 'HordeKill':
                candidates.append((delta, i, compatible))
        if candidates:
            delta, i, compatible = min(candidates)
            if audit is not None:
                audit['matched' if compatible else 'conflicts'] += 1
                audit['maxDelta'] = max(audit['maxDelta'],round(delta,2))
            used.add(i)
            if compatible and not player_for(lookup, events[i].get('KillerName','')) and not events[i].get('KillerTeam'):
                if audit is not None:
                    audit['filled'] += 1
                result[i] = dict(events[i], KillerTeam=row['KillerTeam'])
        else:
            if audit is not None:
                audit['supplemented'] += 1
            result.append(row)
            added = True
    return sorted(result,key=lambda e:e['EventTime']), added


class LiveEvents:
    """Owned by the existing collection worker (no extra thread)."""
    def __init__(self, clock=time.monotonic, connect=socket.create_connection):
        self.clock, self.connect = clock, connect
        self.sock = None
        self.decoder = Decoder()
        self.rows = []
        self.last = None
        self.high = -1
        self.retry = 0
        self.signature = None
        self.status = '대기'

    def close(self):
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None
        self.decoder = Decoder()

    def suspend(self):
        self.close()
        self.last = None
        self.status = '대기'

    def record(self, ev, at):
        row = convert(ev, at)
        if row is None:
            return
        for old in reversed(self.rows):
            if old['EventName'] != row['EventName']:
                continue
            if row['EventName'] == 'HordeKill':
                if old.get('MonsterID') == row['MonsterID'] and abs(at-old['EventTime']) < 30:
                    return
            elif abs(at-old['EventTime']) < 20:
                return
        if len(self.rows) < 256:
            self.rows.append(row)

    def sample(self, data, blocked=False):
        at, wall = data['gameData']['gameTime'], self.clock()
        if not spectator_only(data):
            self.suspend()
            self.rows.clear()
            self.high = -1
            self.signature = None
            self.status = '관전 확인 대기'
            return []
        signature = tuple(sorted((str(p.get('team','')),str(p.get('rawChampionName','')))
                                 for p in data.get('allPlayers',[]) if isinstance(p,dict)))
        if self.signature is not None and signature != self.signature:
            self.suspend()
            self.rows.clear()
            self.high = -1
        self.signature = signature
        last = self.last
        self.last = (at,wall)
        if blocked or at < self.high or (last and (wall-last[1]>3 or not 0<=at-last[0]<=3)):
            self.close()
            self.high = max(self.high, at)
            self.status = '탐색/동기화 대기'
            return [r for r in self.rows if r['EventTime']<=at]
        self.high = max(self.high, at)
        if self.sock is None and wall >= self.retry:
            self.retry = wall+5
            try:
                self.sock = self.connect(('127.0.0.1', PORT), timeout=.08)
                self.sock.setblocking(False)
                self.status = '연결됨'
            except OSError:
                self.close()
                self.status = '연결 대기'
        elif self.sock:
            try:
                # One bounded read per poll. Never block the scoreboard.
                chunk = self.sock.recv(MAX_BUFFER)
                if not chunk:
                    self.close()
                    self.status = '연결 대기'
                else:
                    for ev in self.decoder.feed(chunk):
                        self.record(ev,at)
            except BlockingIOError:
                pass
            except OSError:
                self.close()
                self.status = '연결 대기'
        return [r for r in self.rows if r['EventTime']<=at]
