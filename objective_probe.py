"""Read-only, one-shot local diagnostics. Print aggregate diagnostics, never raw events."""
import http.client
import json
import re
from collections import Counter

from camera_probe import get
from spectator import history, merge_events, number, player_for, team_lookup, turret_owner


def fetch(path):
    try:
        obj = get(path)
        return obj if isinstance(obj, dict) else None
    except (OSError, http.client.HTTPException, ValueError, TypeError):
        return None


def counts(rows):
    return {key: sum(e.get('EventName') == key for e in rows)
            for key in ('DragonKill', 'TurretKilled', 'BaronKill', 'ChampionKill', 'HeraldKill', 'HordeKill')}


def overlay_summary(port=8765):
    """Compare the running desktop output, without returning team or player labels."""
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=1)
    try:
        conn.request('GET', '/overlay')
        res = conn.getresponse()
        if res.status != 200:
            return None
        packet = json.loads(res.read(65536))
        hud = packet.get('hud') or {}
        score = packet.get('score') or {}
        dragons = hud.get('dragons')
        return {
            'clock': score.get('clock'), 'replay': packet.get('replay'),
            'hud': bool(hud), 'towers': hud.get('towers'),
            'dragons': [len(side) for side in dragons] if dragons else None,
            'partial': hud.get('partial', []),
            'dragonAlerts': sum(e.get('kind') in ('용', '장로') for e in hud.get('feed', [])),
        }
    except (OSError, http.client.HTTPException, ValueError, TypeError, AttributeError):
        return None
    finally:
        conn.close()


def event_summary(group):
    # Count event types BEFORE history() rejects records with invalid times.
    rows = group.get('Events') if isinstance(group, dict) else group
    if not isinstance(rows, list):
        return None
    rows = [row for row in rows if isinstance(row, dict)]
    names = Counter()
    turrets = {}
    for row in rows:
        kind = str(row.get('EventName', ''))
        names[kind if re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_]{0,63}', kind) else 'unknown'] += 1
        if kind == 'TurretKilled':
            ident = str(row.get('TurretKilled') or '').upper()
            if ident:
                turrets.setdefault(ident, []).append(row.get('EventTime'))
    groups = {'T1': [], 'T2': [], 'other': []}
    for key, times in sorted(turrets.items()):
        side = {0: 'T1', 1: 'T2'}.get(turret_owner(key), 'other')
        groups[side].append([len(times), len({t for t in times if number(t)})])
    # No event payloads, player names or raw identifiers in the report.
    return {
        'names': dict(names),
        'invalidTimes': sum(not number(row.get('EventTime')) for row in rows),
        'dragonTypeFields': sum('DragonType' in row for row in rows),
        'noTurretId': names['TurretKilled'] - sum(map(len, turrets.values())),
        'turrets': {key: sorted(values) for key, values in groups.items()},
    }


def report():
    spec = fetch('/swagger/v3/openapi.json') or fetch('/swagger/v2/swagger.json') or {}
    playback = fetch('/replay/playback') or {}
    render = fetch('/replay/render') or {}
    game = fetch('/liveclientdata/allgamedata') or {}
    extra = fetch('/liveclientdata/eventdata')
    primary = history(game)
    secondary = history({'events': extra})
    events = merge_events(primary, secondary)
    lookup = team_lookup({'allPlayers': game.get('allPlayers', [])})
    return {
        'version': 2,
        'mapNumber': game.get('gameData', {}).get('mapNumber'),
        'gameMode': game.get('gameData', {}).get('gameMode'),
        'overlay': overlay_summary(),
        'replayGET': sorted(k for k, v in spec.get('paths', {}).items()
                            if k.startswith('/replay/') and 'get' in v),
        'playbackTime': playback.get('time'),
        'neutralTimersVisible': render.get('interfaceNeutralTimers'),
        'gameTime': game.get('gameData', {}).get('gameTime'),
        'allgamedata': counts(primary) if 'events' in game else None,
        'eventdata': counts(secondary) if extra and 'Events' in extra else None,
        'merged': counts(events),
        'logs': {'all': event_summary(game.get('events')), 'extra': event_summary(extra)},
        'byGameTime': counts(merge_events(primary, secondary, through=game['gameData']['gameTime']))
            if number(game.get('gameData', {}).get('gameTime')) else None,
        'dragonsWithoutTeam': sum(e.get('EventName') == 'DragonKill'
            and not player_for(lookup, e.get('KillerName', ''))
            and e.get('KillerTeam') not in ('ORDER', 'CHAOS', 100, 200) for e in events),
    }


if __name__ == '__main__':
    print(json.dumps(report(), ensure_ascii=False))
