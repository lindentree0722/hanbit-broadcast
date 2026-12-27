"""Read-only, one-shot local diagnostics. Print counts only, never raw events."""
import http.client
import json

from camera_probe import get
from spectator import history, merge_events, player_for, team_lookup


def fetch(path):
    try:
        obj = get(path)
        return obj if isinstance(obj, dict) else None
    except (OSError, http.client.HTTPException, ValueError, TypeError):
        return None


def counts(rows):
    return {key: sum(e.get('EventName') == key for e in rows)
            for key in ('DragonKill', 'TurretKilled', 'BaronKill', 'ChampionKill')}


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
        'replayGET': sorted(k for k, v in spec.get('paths', {}).items()
                            if k.startswith('/replay/') and 'get' in v),
        'playbackTime': playback.get('time'),
        'neutralTimersVisible': render.get('interfaceNeutralTimers'),
        'gameTime': game.get('gameData', {}).get('gameTime'),
        'allgamedata': counts(primary) if 'events' in game else None,
        'eventdata': counts(secondary) if extra and 'Events' in extra else None,
        'merged': counts(events),
        'dragonsWithoutTeam': sum(e.get('EventName') == 'DragonKill'
            and not player_for(lookup, e.get('KillerName', ''))
            and e.get('KillerTeam') not in ('ORDER', 'CHAOS', 100, 200) for e in events),
    }


if __name__ == '__main__':
    print(json.dumps(report(), ensure_ascii=False))
