"""Sanitize Live Client samples. No account identifiers leave this module."""
import math
import re
import threading

SIDES = ('ORDER', 'CHAOS')
OBJECTIVES = {'DragonKill': '용', 'BaronKill': '바론', 'ChampionKill': '처치'}


def number(x):
    return type(x) in (int, float) and 0 <= x <= 86400


def icon_id(name):
    return name if isinstance(name, str) and re.fullmatch('[A-Za-z0-9]{1,40}', name) else ''


def slot(data):
    raw = data.get('rawDisplayName', '').split('_')[-1]
    return dict(name=data.get('displayName', '')[:12], icon=icon_id(raw))


def extract(data):
    now = data['gameData']['gameTime']
    players, lookup, gold = [], {}, [0, 0]
    for side, team in enumerate(SIDES):
        rows = [p for p in data['allPlayers'] if p['team'] == team]
        for p in rows:
            champ = p.get('championName', '')[:24]
            icon = icon_id(p.get('rawChampionName', '').split('_')[-1])
            spells = p.get('summonerSpells') or {}
            items = [i['itemID'] for i in p.get('items', []) if type(i.get('itemID')) is int and i.get('slot', 0)<6][:6]
            row = dict(name=champ, icon=icon, side=side, items=items,
                       spells=[slot(spells.get('summonerSpell'+k) or {}) for k in '12'],
                       level=p.get('level'), death=math.ceil(p.get('respawnTimer',0)) if p.get('isDead') else 0)
            players.append(row)
            for key in ('summonerName','riotId','riotIdGameName'):
                name = p.get(key)
                if name:
                    if name in lookup and lookup[name] is not row:
                        lookup[name] = None
                    else:
                        lookup[name] = row
            value = p.get('totalGold')
            if gold[side] is not None:
                gold[side] = gold[side]+value if number(value) else None
    result = dict(players=players, gold=gold, feed=[], timers={}, dragons=None, towers=None)
    events = (data.get('events') or {}).get('Events')
    if not isinstance(events, list) or not any(isinstance(e,dict) and e.get('EventName')=='GameStart' for e in events):
        # Partial logs can still drive kill notifications, but not objective history.
        if not isinstance(events, list):
            return result
        complete = False
    else:
        complete = True
    dragons, towers = [[], []], [0, 0]
    dragon, baron, elder = 300, 1200, False
    seen = set()
    for e in sorted((e for e in events if isinstance(e,dict) and number(e.get('EventTime')) and e['EventTime']<=now), key=lambda e:e['EventTime']):
        kind, at = e.get('EventName'), e['EventTime']
        ident = e.get('EventID', (kind,at,e.get('VictimName')))
        if ident in seen:
            continue
        seen.add(ident)
        killer = lookup.get(e.get('KillerName'))
        victim = lookup.get(e.get('VictimName'))
        side = killer['side'] if killer else None
        if kind == 'TurretKilled':
            turret = e.get('TurretKilled','')
            if turret.startswith(('Turret_T1_', 'Turret_T2_')):
                towers[int(turret.startswith('Turret_T1_'))] += 1
            elif side is not None:
                towers[side] += 1
            else:
                result['unknownTower'] = True
        if kind == 'DragonKill':
            dtype = e.get('DragonType','')
            if dtype == 'Elder':
                elder = True
            elif side is None:
                dragons = None
            elif dragons is not None:
                dragons[side].append(dtype)
                elder = len(dragons[side]) >= 4
            dragon = at+360 if elder else at+300 if dragons is not None else None
        if kind == 'BaronKill':
            baron = at+360
        if kind in OBJECTIVES and now-at < 5:
            result['feed'].append(dict(at=at, side=side, kind='장로' if e.get('DragonType')=='Elder' else OBJECTIVES[kind],
                killer=killer['name'] if killer else '', victim=victim['name'] if victim else '',
                left=killer['icon'] if killer else '', right=victim['icon'] if victim else ''))
    result['feed'] = result['feed'][-4:][::-1]
    if not complete:
        return result
    result['dragons'] = dragons
    result['towers'] = None if result.pop('unknownTower',False) else towers
    for title, deadline in [('장로' if elder else '용',dragon), ('바론',baron)]:
        if deadline and deadline>now:
            result['timers'][title] = math.ceil(deadline-now)
    return result


class Cooldowns:
    def __init__(self):
        self.lock = threading.Lock()
        self.ends = {}
        self.match = None

    def enter(self, match, now, player, key, seconds):
        with self.lock:
            if match != self.match:
                self.ends.clear()
                self.match = match
            if seconds:
                self.ends[player,key] = now+seconds
            else:
                self.ends.pop((player,key),None)

    def read(self, match, now):
        with self.lock:
            if self.match != match:
                return {}
            return {str(i)+k:end-now for (i,k),end in self.ends.items() if end>now}
