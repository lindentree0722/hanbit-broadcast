"""Read-only, aggregate output. Run on the observer PC with the app open."""
from urllib.request import build_opener, ProxyHandler
from concurrent.futures import ThreadPoolExecutor
import json
from scoreboard import _read_api, parse
from local_client import read
from postgame_probe import report as result
from draft_probe import report as draft
from herald_probe import sample
from obs_setup import URLS


def scene_check():
    client=build_opener(ProxyHandler({}))
    available=0
    for url in (*URLS,'/overlay','/graphics-state','/scene-state','/waiting-state'):
        with client.open('http://127.0.0.1:8765'+url,timeout=2) as response:
            if response.status==200 and response.read(1):
                available+=1
    return dict(available=available,expected=len(URLS)+4)


def game_check():
    data=_read_api('allgamedata',1)
    frame=parse(data,require_full=True)
    frame['inventories']=sum(isinstance(p.get('items'),list) for p in data['allPlayers'])
    frame['goldFields']=sum(type(p.get('totalGold')) in (int,float) for p in data['allPlayers'])
    return frame


def check(fn):
    try:
        return fn()
    except Exception as exc:
        return dict(unavailable=type(exc).__name__)


def phase():
    value=read('phase')
    return value if value in ('Lobby','ChampSelect','InProgress','EndOfGame','WaitingForStats',
                              'PreEndOfGame','None','GameStart','Reconnect') else 'other'


if __name__=='__main__':
    tasks=dict(scenes=scene_check,phase=phase,match=game_check,herald=sample,
               draft=draft,postgame=result)
    with ThreadPoolExecutor(max_workers=4) as pool:
        output=dict(zip(tasks,pool.map(check,tasks.values())))
    print(json.dumps(output,ensure_ascii=False,indent=2))
