"""Sanitize Live Client samples. No account identifiers leave this module."""
import math
import re

SIDES = ('ORDER', 'CHAOS')
OBJECTIVES = {'DragonKill': '용', 'BaronKill': '바론', 'ChampionKill': '처치'}


def number(x):
    return type(x) in (int, float) and 0 <= x <= 86400


def icon_id(name):
    return name if isinstance(name, str) and re.fullmatch('[A-Za-z0-9]{1,40}', name) else ''


def history(data):
    group = data.get('events')
    if not isinstance(group, dict):
        return []
    records = group.get('Events')
    return [e for e in records if isinstance(e, dict) and number(e.get('EventTime'))] if isinstance(records, list) else []


def complete_history(events):
    # A client may omit GameStart. Only trust totals if the event stream
    # starts at zero with contiguous IDs, or includes the original start.
    ids = {e.get("EventID") for e in events if type(e.get("EventID")) is int}
    start = any(e.get('EventName') == 'GameStart' for e in events)
    if ids and min(ids) == 0:
        return max(ids) == len(ids)-1
    return start


def extract(data, partial=False):
    now = data['gameData']['gameTime']
    lookup, gold = {}, [0, 0]
    for side, team in enumerate(SIDES):
        rows = [p for p in data['allPlayers'] if p['team'] == team]
        for p in rows:
            champ = (p.get('championName') or '')[:24]
            icon = icon_id((p.get('rawChampionName') or '').split('_')[-1])
            row = dict(name=champ, icon=icon, side=side)
            for key in ('summonerName','riotId','riotIdGameName'):
                name = p.get(key)
                if isinstance(name, str) and name:
                    for alias in (name, name.partition('#')[0]):
                        alias = alias.casefold()
                        lookup[alias] = row if lookup.get(alias, row) is row else None
            value = p.get('totalGold')
            if gold[side] is not None:
                gold[side] = gold[side]+value if number(value) else None
    result = dict(gold=gold, feed=[], timers={}, dragons=None, towers=None)
    events = [e for e in history(data) if e['EventTime'] <= now]
    complete = not partial and complete_history(events)
    dragons, towers = [[], []], [0, 0]
    dragon, baron, elder = 300, 1200, False
    elemental_kills = 0
    seen = set()
    tower_known = True
    for e in sorted(events, key=lambda e: e['EventTime']):
        kind, at = e.get('EventName'), e['EventTime']
        ident = e.get('EventID')
        if type(ident) is not int:
            ident = (kind, at, e.get('VictimName'), e.get('TurretKilled'), e.get('KillerName'))
        if ident in seen:
            continue
        seen.add(ident)
        killer = lookup.get(str(e.get('KillerName', '')).casefold())
        victim = lookup.get(str(e.get('VictimName', '')).casefold())
        side = killer['side'] if killer else None
        if side is None:
            side = {'ORDER': 0, 'CHAOS': 1, 100: 0, 200: 1}.get(e.get('KillerTeam'))
        if kind == 'TurretKilled':
            turret = str(e.get('TurretKilled', '')).upper()
            if turret.startswith(('TURRET_T1_', 'TURRET_T2_')):
                towers[int(turret.startswith('TURRET_T1_'))] += 1
            elif side is not None:
                towers[side] += 1
            else:
                tower_known = False
        if kind == 'DragonKill':
            dtype = str(e.get('DragonType') or '').title()
            if dtype == 'Elder':
                elder = True
            else:
                elemental_kills += 1
                if side is None:
                    dragons = None
                elif dragons is not None:
                    dragons[side].append(dtype)
                    elder = len(dragons[side]) >= 4
            # Before a fourth elemental kill, unknown ownership cannot
            # change the timer. Thereafter avoid guessing a soul.
            if elder:
                dragon = at + 360
            elif (complete and (dragons is not None or elemental_kills < 4)) or at < 1200:
                dragon = at + 300
            else:
                dragon = None
        if kind == 'BaronKill':
            baron = at+360
        if kind in OBJECTIVES and now-at < 5:
            result['feed'].append(dict(at=at, side=side,
                kind='장로' if kind == 'DragonKill' and dtype == 'Elder' else OBJECTIVES[kind],
                killer=killer['name'] if killer else '', victim=victim['name'] if victim else '',
                left=killer['icon'] if killer else '', right=victim['icon'] if victim else ''))
    result['feed'] = result['feed'][-4:][::-1]
    if complete:
        result['dragons'] = dragons
        result['towers'] = towers if tower_known else None
    # The initial spawn schedule is independent of event availability.
    # Keep both slots present even when no reliable countdown is running.
    for title, deadline in [('장로' if elder else '용', dragon), ('바론', baron)]:
        result['timers'][title] = math.ceil(deadline-now) if deadline and deadline > now else None
    return result
