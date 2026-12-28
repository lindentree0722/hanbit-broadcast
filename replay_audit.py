"""Replay-only diagnostics. No writes to the game and no raw payloads on disk."""
import http.client
import json
from pathlib import Path
import time
from scoreboard import _read_api, parse
from spectator import history, merge_events, number
from herald import eye_holder

KINDS = ('DragonKill','HeraldKill','HordeKill','BaronKill','ChampionKill','Multikill','TurretKilled')
ERRORS = (OSError,http.client.HTTPException,ValueError,KeyError,TypeError,AttributeError,OverflowError)


def inventory(players):
    from roster import sizes
    try:
        sizes(players)
    except ValueError:
        return None
    p=eye_holder(players)
    return dict(items=sum(isinstance(x.get('items'),list) for x in players),
                eye=p['team'] if p else None)


def overlay():
    conn=http.client.HTTPConnection('127.0.0.1',8765,timeout=.5)
    try:
        conn.request('GET','/overlay')
        r=conn.getresponse()
        if r.status!=200:
            return None
        packet=json.loads(r.read(131072))
        hud=packet.get('hud') or {}
        def nums(source,keys):
            return {k:source[k] for k in keys if number(source.get(k))}
        return dict(clock=nums(packet.get('score') or {},['clock']).get('clock'),
                    replay=packet.get('replay') is True,
                    timers=nums(hud.get('timers') or {},['용','장로','바론']),
                    vision=nums(hud.get('vision') or {},['dragon','grubs','herald','baron']),
                    purchases=len(hud.get('purchases',[])),notices=len(hud.get('notices',[])))
    finally:
        conn.close()


def summarize(game,extra,players,previous=None):
    frame=parse(game)
    now=game['gameData']['gameTime']
    primary=history(game)
    secondary=history(dict(events=extra))
    merged=merge_events(primary,secondary,through=now)
    def counts(rows):
        return [sum(e.get('EventName')==kind and e['EventTime']<=now for e in rows)
                for kind in KINDS]
    return dict(t=round(now,2),rewind=previous is not None and now<previous-.5,
                kills=[frame['blue_kills'],frame['red_kills']],
                all=counts(primary) if isinstance((game.get('events') or {}).get('Events'),list) else None,
                extra=counts(secondary) if isinstance((extra or {}).get('Events'),list) else None,
                merged=counts(merged),inventory=inventory(game['allPlayers']),
                playerlist=inventory(players),
                stolen=sum(str(e.get('Stolen')).lower()=='true' for e in merged
                           if e.get('EventName') in KINDS[:4]))


def optional(fn,*args):
    try:
        return fn(*args)
    except ERRORS:
        return None


def run():
    target=Path('Hanbit-Replay-'+time.strftime('%Y%m%d-%H%M%S')+'.jsonl')
    print('Read-only replay check. Press ENTER here to stop. Output:',target,flush=True)
    import msvcrt
    previous=None
    with target.open('x',encoding='utf8') as out:
        print(json.dumps(dict(version=1,order=KINDS)),file=out,flush=True)
        while True:
            start=time.monotonic()
            game=optional(_read_api,'allgamedata',1)
            row=None
            if game:
                row=optional(summarize,game,optional(_read_api,'eventdata',.5),
                             optional(_read_api,'playerlist',.5),previous)
            if row:
                row['overlay']=optional(overlay)
                previous=row['t']
                print('Game',row['t'],'Kills',row['kills'],'Events',row['merged'],
                      'REWIND' if row['rewind'] else '',flush=True)
            else:
                row=dict(waiting=True)
                print('Waiting for replay...',flush=True)
            print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
            while time.monotonic()-start<1:
                if msvcrt.kbhit() and msvcrt.getwch()=='\r':
                    return
                time.sleep(.05)
            if msvcrt.kbhit() and msvcrt.getwch()=='\r':
                return


if __name__=='__main__':
    try:
        run()
    except KeyboardInterrupt:
        pass
