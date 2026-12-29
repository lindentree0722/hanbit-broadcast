"""Sanitize Live Client samples. No account identifiers leave this module."""
import math
import re
from herald import holder_card

SIDES = ('ORDER', 'CHAOS')
OBJECTIVES = {'DragonKill': '용', 'BaronKill': '바론', 'ChampionKill': '처치'}


def number(x):
    return type(x) in (int, float) and 0 <= x <= 86400


def icon_id(name):
    return name if isinstance(name, str) and re.fullmatch('[A-Za-z0-9]{1,40}', name) else ''


def history(data):
    group = data.get('events')
    records = group.get('Events') if isinstance(group, dict) else group
    return [e for e in records if isinstance(e, dict) and number(e.get('EventTime'))] if isinstance(records, list) else []


def complete_history(events):
    # A client may omit GameStart. Only trust totals if the event stream
    # starts at zero with contiguous IDs, or includes the original start.
    # Spectator joins may restart IDs at zero with a late GameStart.
    if any(e.get("EventName") == "GameStart" and e["EventTime"] > 5 for e in events):
        return False
    ids = {e.get("EventID") for e in events if type(e.get("EventID")) is int}
    start = any(e.get('EventName') == 'GameStart' for e in events)
    if ids and min(ids) == 0:
        return max(ids) == len(ids)-1
    return start


def turret_text(identifier, map_number):
    fallback = '포탑 파괴'
    if map_number not in (None, 11):
        return fallback
    key = str(identifier).upper()
    old = re.fullmatch(r'TURRET_T[12]_([LCR])_0([1-5])_A', key)
    if old:
        lane, index = old.groups()
        if lane == 'C' and index in ('1','2'):
            return '넥서스 포탑 파괴'
        tier = (6 if lane == 'C' else 4) - int(index)
        if 1 <= tier <= 3:
            name = {'L':'탑','C':'미드','R':'바텀'}[lane]
            return f'{name} {tier}차 포탑 파괴'
    # Do not extrapolate other lane codes from the named mid format.
    mid = re.fullmatch(r'TURRET_T(?:ORDER|CHAOS)_L2_P([123])(?:_[0-9]+)*', key)
    if mid:
        return f'미드 {mid[1]}차 포탑 파괴'
    return fallback


def turret_owner(identifier):
    """Destroyed structure owner, not the team credited for destroying it."""
    value = str(identifier).upper()
    if value.startswith(('TURRET_T1_', 'TURRET_TORDER_')):
        return 0
    if value.startswith(('TURRET_T2_', 'TURRET_TCHAOS_')):
        return 1
    return None


def event_key(event):
    # A seek can renumber events. Neither API guarantees unique IDs across
    # separate responses. Count distinct turret identifiers conservatively.
    # A respawned structure may reuse its ID. The probe reports distinct times.
    kind = event.get('EventName')
    if kind == 'TurretKilled' and event.get('TurretKilled'):
        return kind, str(event['TurretKilled']).upper()
    if kind == 'HordeKill':
        field = 'MonsterID' if event.get('MonsterID') is not None else 'EventID'
        ident = event.get(field)
        return kind, event['EventTime'], field, str(ident) if ident is not None else ''
    return kind, event['EventTime'], replay_identity(event) or str(event.get('VictimName'))


def replay_identity(event):
    # A multikill can advance in under one second. Include the streak.
    fields = {'ChampionKill': ('VictimName','KillerName'),
              'Multikill': ('KillerName','KillStreak'),
              'InhibKilled': ('InhibKilled',),
              'DragonKill': ('DragonType',), 'BaronKill': ('EventName',),
              'HeraldKill': ('EventName',)}.get(event.get('EventName'))
    if fields and all(event.get(k) for k in fields):
        return tuple(str(event[k]) for k in fields)
    return None


def merge_events(*logs, through=None):
    merged = {}
    for log in logs:
        grub_ids, grub_ordinals = {}, {}
        for event in log:
            # A rewind may leave later events in the log. Remove them BEFORE
            # grouping by structure ID, including their killer/team metadata.
            if through is not None and event['EventTime'] > through:
                continue
            key = event_key(event)
            if event.get('EventName') == 'HordeKill':
                # EventIDs can be renumbered on seek or differ between APIs.
                # Preserve multiplicity within a log, not across snapshots.
                at = event['EventTime']
                if key not in grub_ids:
                    grub_ids[key] = grub_ordinals.get(at,0)
                    grub_ordinals[at] = grub_ids[key]+1
                key = ('HordeKill',at,grub_ids[key])
            if key not in merged or event['EventTime'] < merged[key]['EventTime']:
                merged[key] = event
            else:
                if event['EventTime'] != merged[key]['EventTime']:
                    continue
                # Prefer the main payload but fill missing killer/team fields.
                merged[key] = {**event, **{k: v for k, v in merged[key].items()
                                           if v is not None and v != ''}}
    result, recent = [], {}
    for event in sorted(merged.values(), key=lambda e: e['EventTime']):
        identity = replay_identity(event)
        if identity:
            key = event['EventName'], identity
            index = recent.get(key)
            if index is not None and event['EventTime']-result[index]['EventTime'] <= 1:
                result[index] = {**event, **result[index]}
                continue
            recent[key] = len(result)
        result.append(event)
    return result


def team_lookup(data):
    lookup = {}
    for player in data['allPlayers']:
        for key in ('summonerName', 'riotId', 'riotIdGameName'):
            name = player.get(key)
            if isinstance(name, str) and name:
                for alias in (name, name.partition('#')[0]):
                    alias = alias.casefold()
                    lookup[alias] = player if lookup.get(alias, player) is player else None
    return lookup


def player_for(lookup, name):
    key = str(name).casefold()
    return lookup.get(key, lookup.get(key.partition('#')[0]))


def objective_team(event, lookup):
    if event.get('EventName') not in ('DragonKill','BaronKill'):
        return None
    code = str(event.get('KillerTeam', '')).strip().upper()
    if code in ('100', 'ORDER', 'BLUE'):
        return 'ORDER'
    if code in ('200', 'CHAOS', 'RED'):
        return 'CHAOS'
    assists = event.get('Assisters')
    if not isinstance(assists,list):
        return None
    sides = {p['team'] for name in assists if (p:=player_for(lookup,name))}
    return next(iter(sides)) if len(sides)==1 else None


class ObjectiveLog:
    """One match, in memory. Never cache names, tags or raw API payloads."""
    def __init__(self):
        self.rows = {}

    def combine(self, data, events):
        lookup = team_lookup(data)
        now = data['gameData']['gameTime']
        grub_ordinals = {}
        for e in events:
            if (e.get('EventName') not in ('DragonKill', 'BaronKill', 'TurretKilled', 'HeraldKill', 'HordeKill', 'InhibKilled')
                    or e['EventTime'] > now):
                continue
            row = {key: e[key] for key in ('EventName', 'EventTime', 'DragonType',
                   'TurretKilled', 'InhibKilled', 'KillerTeam', 'EventID', 'MonsterID') if key in e}
            killer = player_for(lookup, e.get('KillerName', ''))
            if killer:
                row['KillerTeam'] = killer['team']
            elif not row.get('KillerTeam') and (team:=objective_team(e,lookup)):
                row['KillerTeam']=team
            key = event_key(row)
            if row['EventName']=='HordeKill':
                at = row['EventTime']
                index = grub_ordinals.get(at,0)
                grub_ordinals[at] = index+1
                key = ('HordeKill',at,index)
            previous = self.rows.get(key, {})
            if previous and previous['EventTime'] < row['EventTime']:
                continue
            if previous.get('EventTime') != row['EventTime']:
                previous = {}
            self.rows[key] = {**previous, **{
                k: v for k, v in row.items() if v is not None and v != ''}}
        # Retain later observations for live return, never show them on rewind.
        return merge_events(events, (e for e in self.rows.values() if e['EventTime'] <= now))


def champion_name(player):
    return ((player or {}).get('championName') or '')[:24]


def champion_icon(player):
    return icon_id(((player or {}).get('rawChampionName') or '').split('_')[-1])


def extract(data, partial=False):
    now = data['gameData']['gameTime']
    lookup, gold = team_lookup(data), [0, 0]
    for side, team in enumerate(SIDES):
        rows = [p for p in data['allPlayers'] if p['team'] == team]
        for p in rows:
            value = p.get('totalGold')
            if gold[side] is not None:
                gold[side] = gold[side]+value if number(value) else None
    result = dict(gold=gold, feed=[], timers={}, dragons=None, towers=None)
    holder = holder_card(data['allPlayers'])
    if holder:
        result['herald'] = holder
    events = [e for e in history(data) if e['EventTime'] <= now]
    complete = not partial and complete_history(events)
    from notices import recent
    notices = recent(merge_events(events),now,lookup,complete)
    if notices:
        result['notices'] = notices
    dragons, towers, grubs = [[], []], [0, 0], [0, 0]
    dragon, baron, elder = 300, 1200, False
    from comparison import lineup
    if teams := lineup(data['allPlayers']):
        result['lineup'] = teams
        from comparison import ROLES
        metrics = [[], []]
        for player in data['allPlayers']:
            role = player.get('position')
            vision = player['scores'].get('wardScore')
            level = player.get('level')
            items = [[i['itemID'],i.get('count',1)] for i in player['items']
                     if isinstance(i,dict) and type(i.get('itemID')) is int
                     and type(i.get('count',1)) is int]
            metrics[SIDES.index(player['team'])].append(dict(
                role=ROLES.index(role) if role in ROLES else None,
                cs=player['scores']['creepScore'],vision=vision if number(vision) else None,
                level=level if number(level) else None,items=items))
        result['metrics'] = metrics
    import os
    from comparison import estimate_gold, GOLD_PROFILES
    patch=os.environ.get('HANBIT_ESTIMATE_PATCH','')
    version=str(data['gameData'].get('gameVersion') or patch)
    profile=GOLD_PROFILES.get(patch) if '.'.join(version.split('.')[:2])==patch else None
    bonuses=[0,0]
    elemental_kills = 0
    tower_known = dragon_known = True
    recent_keys = ('ChampionKill','TurretKilled','DragonKill','BaronKill')
    trend = dict(counts=[[0]*4,[0]*4],partial=not complete)
    if events:
        result['trend'] = trend
    for e in merge_events(events):
        kind, at = e.get('EventName'), e['EventTime']
        killer = player_for(lookup, e.get('KillerName', ''))
        victim = player_for(lookup, e.get('VictimName', ''))
        side = SIDES.index(killer['team']) if killer else None
        if side is None:
            side = {'ORDER': 0, 'CHAOS': 1, 100: 0, 200: 1}.get(e.get('KillerTeam'))
        # A last hit proves the team, never who picked up the Eye.
        if (kind == 'HeraldKill' and not holder and side is not None and now-at < 5):
            result['herald'] = dict(side=side)
        if kind == 'HordeKill' and side is not None:
            grubs[side] += 1
        if profile and kind == 'TurretPlateDestroyed' and side is not None:
            bonuses[side]+=profile['plate']
        if kind == 'TurretKilled':
            owner = turret_owner(e.get('TurretKilled'))
            if owner is not None:
                towers[1 - owner] += 1
            elif side is not None:
                towers[side] += 1
            else:
                tower_known = False
        if kind == 'DragonKill':
            dtype = str(e.get('DragonType') or '').title()
            if side is None and (team:=objective_team(e,lookup)) in SIDES:
                side=SIDES.index(team)
            if dtype == 'Elder':
                elder = True
                if side is not None and now-at < 150:
                    result['elderBuff'] = dict(side=side, at=at)
            else:
                elemental_kills += 1
                result.setdefault('drakeRows',[]).append(dict(at=at,side=side,element=dtype))
                if side is None:
                    dragon_known = False
                else:
                    dragons[side].append(dtype)
                    elder = elder or len(dragons[side]) >= 4
            # Before a fourth elemental kill, unknown ownership cannot
            # change the timer. Thereafter avoid guessing a soul.
            if elder:
                dragon = at + 360
            elif (complete and (dragon_known or elemental_kills < 4)) or at < 1200:
                dragon = at + 300
            else:
                dragon = None
        if kind == 'BaronKill':
            baron = at+360
            if side is None:
                side={'100':0,'200':1,'BLUE':0,'RED':1,'ORDER':0,'CHAOS':1}.get(
                    str(e.get('KillerTeam','')).strip().upper())
            if side is None and (team:=objective_team(e,lookup)) in SIDES:
                side=SIDES.index(team)
            if profile and side is not None:
                bonuses[side]+=profile['baron']
            if now-at<180:
                result['baronAt']=at
            if side is not None and now-at<180:
                result['baronBuff']=dict(side=side,at=at)
        labels = {'InhibKilled':'억제기 파괴',
                  'HeraldKill':'협곡의 전령 처치', 'HordeKill':'공허 유충 처치',
                  'DragonKill':'장로 드래곤 처치' if kind == 'DragonKill' and dtype == 'Elder' else '드래곤 처치',
                  'BaronKill':'내셔 남작 처치'}
        if kind == 'ChampionKill':
            result.setdefault('recentEvents', []).append(dict(
                at=at,side=side,kill=True,killer=champion_name(killer),
                victim=champion_name(victim)))
        elif kind == 'TurretKilled':
            destroyed = owner if owner is not None else (1-side if side is not None else None)
            result.setdefault('recentEvents', []).append(dict(
                at=at,side=destroyed,turret=True,
                text=turret_text(e.get('TurretKilled'),data['gameData'].get('mapNumber'))))
        elif kind in labels and at <= now:
            result.setdefault('recentEvents', []).append(dict(at=at,side=side,text=labels[kind]))
        if kind in recent_keys and now-at < 180:
            credit = 1-owner if kind=='TurretKilled' and owner is not None else side
            if credit is None:
                trend['partial'] = True
            else:
                trend['counts'][credit][recent_keys.index(kind)] += 1
        if kind in OBJECTIVES and now-at < 5:
            result['feed'].append(dict(at=at, side=side,
                kind='장로' if kind == 'DragonKill' and dtype == 'Elder' else OBJECTIVES[kind],
                stolen=kind == 'BaronKill' and str(e.get('Stolen')).lower() == 'true',
                killer=champion_name(killer), victim=champion_name(victim),
                left=champion_icon(killer), right=champion_icon(victim)))
    # Reserve space for objective kills during a busy fight.
    feed = list(reversed(result['feed']))
    result['feed'] = sorted(feed, key=lambda e: e['kind'] == '처치')[:4]
    result['feed'].sort(key=lambda e: -e['at'])
    # Keep the previous three until each individual kill leaves the live feed.
    if 'recentEvents' in result:
        visible = {(e['at'], e['victim']) for e in result['feed'] if e['kind']=='처치'}
        result['recentEvents'] = [e for e in result['recentEvents']
            if not e.get('kill') or (e['at'], e['victim']) not in visible][-3:]
    # A partial log proves a lower bound, never an exact total or zero.
    for field, counts, known in [('dragons', dragons, dragon_known),
                                 ('towers', towers, tower_known)]:
        if complete and known:
            result[field] = counts
        else:
            result.setdefault('partial', []).append(field)
            if any(counts):
                result[field] = counts
    # Missing HordeKill is not evidence of a zero. Only publish observed
    # lower bounds after a kill; a manual score edit may set exact zeros.
    if complete and tower_known and profile and data['gameData'].get('mapNumber')==11:
        estimate=estimate_gold(result.get('lineup'),towers,now,patch,bonuses)
        if estimate:
            result['estimatedGold']=estimate
    if any(grubs):
        result['grubs'] = [n or None for n in grubs]
    if complete and dragon is not None and now >= dragon:
        result['drakeSpawnAt'] = dragon
    # The initial spawn schedule is independent of event availability.
    # Keep both slots present even when no reliable countdown is running.
    for title, deadline in [('장로' if elder else '용', dragon), ('바론', baron)]:
        result['timers'][title] = math.ceil(deadline)-math.floor(now) if deadline and math.ceil(deadline)>math.floor(now) else None
    return result
