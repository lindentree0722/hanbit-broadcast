"""Read-only field check. Print evidence changes, never account names or raw data."""
import time
import json
from camera_probe import get
from herald import holder_card
from spectator import history, number
from objective_probe import fetch
import http.client


def sample():
    game = fetch('/liveclientdata/allgamedata') or {}
    extra = fetch('/liveclientdata/eventdata')
    try:
        players = get('/liveclientdata/playerlist')
    except (OSError, http.client.HTTPException, ValueError, TypeError):
        players = None
    now = game.get('gameData', {}).get('gameTime')
    def evidence(rows):
        from roster import sizes
        try:
            sizes(rows)
        except ValueError:
            return 'unavailable'
        return holder_card(rows) or 'unconfirmed'
    def kills(group):
        if not isinstance(group, dict) or not isinstance(group.get('Events'),list):
            return None
        return sum(e.get('EventName') == 'HeraldKill' and e['EventTime'] <= now
                   for e in history(dict(events=group))) if number(now) else None
    return now, dict(inventory=evidence(game.get('allPlayers')), playerlist=evidence(players),
                     gameKills=kills(game.get('events')), eventKills=kills(extra))


if __name__ == '__main__':
    previous = last = None
    try:
        while True:
            clock, state = sample()
            if (state != previous or (number(clock) and number(last) and
                                      (clock < last or clock-last >= 10))):
                print(json.dumps(dict(gameTime=clock, **state), ensure_ascii=False), flush=True)
                previous, last = state, clock
            time.sleep(1)
    except KeyboardInterrupt:
        pass
