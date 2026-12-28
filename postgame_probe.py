"""Sanitize a single result. Do not publish it without operator confirmation."""
import json
from local_client import read, Unavailable

FIELDS = {
    'kills': ('CHAMPIONS_KILLED','kills'),
    'deaths': ('NUM_DEATHS','deaths'),
    'assists': ('ASSISTS','assists'),
    'gold': ('GOLD_EARNED','goldEarned'),
    'damage': ('TOTAL_DAMAGE_DEALT_TO_CHAMPIONS','totalDamageDealtToChampions'),
    'minions': ('MINIONS_KILLED','totalMinionsKilled'),
    'neutral': ('NEUTRAL_MINIONS_KILLED','neutralMinionsKilled'),
    'vision': ('VISION_SCORE','visionScore'),
}


def number(v):
    if isinstance(v,str) and v.isascii() and v.isdigit() and len(v)<9:
        v=int(v)
    return v if type(v) is int and 0<=v<=10000000 else None


def summarize(data):
    if 'info' in data:
        # Offline Match-V5 export. Keep only the fields used by summarize.
        groups = {100: [], 200: []}
        for player in data['info']['participants']:
            side = number(player['teamId'])
            if side not in groups:
                raise ValueError
            groups[side].append(dict(championId=player['championId'],
                                     teamPosition=player.get('teamPosition'), stats=player))
        data = {'teams': [dict(teamId=k,players=v) for k,v in groups.items()]}
    teams={}
    for team in data['teams']:
        side=number(team.get('teamId'))
        if side not in (100,200) or side in teams:
            raise ValueError
        rows=[]
        for p in team['players']:
            stats=p.get('stats') or {}
            row={name:next((number(stats[k]) for k in keys if k in stats),None)
                 for name,keys in FIELDS.items()}
            role=p.get('teamPosition') or p.get('position')
            row['role']=role if role in ('TOP','JUNGLE','MIDDLE','BOTTOM','UTILITY') else None
            row['objectives']=number(stats.get('objectiveTakedowns'))
            row['champion']=number(p.get('championId'))
            if not row['champion']:
                raise ValueError
            if None not in (row['minions'],row['neutral']):
                row['cs']=row['minions']+row['neutral']
            else:
                row['cs']=None
            row['items']=[number(stats.get('ITEM'+str(i),stats.get('item'+str(i)))) for i in range(7)]
            rows.append(row)
        if not 1<=len(rows)<=5 or len({r["champion"] for r in rows})!=len(rows):
            raise ValueError
        if all(p['kills'] is not None and p['assists'] is not None for p in rows):
            kills=sum(p['kills'] for p in rows)
            for p in rows:
                p['participation']=(p['kills']+p['assists'])/kills if kills else None
        teams[side]=rows
    return [teams[100],teams[200]]


def report(data=None):
    teams=summarize(read('result') if data is None else data)
    counts = {key:sum(p[key] is not None for t in teams for p in t)
              for key in (*FIELDS,'champion','cs')}
    counts['complete'] = all(counts[k] == counts['champion']
                             for k in ('kills','deaths','assists','damage','gold'))
    counts['teamGold'] = [sum(p['gold'] for p in team)
                          if all(p['gold'] is not None for p in team) else None
                          for team in teams]
    return counts


if __name__=='__main__':
    try:
        import sys
        if len(sys.argv) == 2:
            with open(sys.argv[1],encoding='utf-8-sig') as stream:
                print(json.dumps(report(json.load(stream))))
        elif len(sys.argv) == 1:
            print(json.dumps(report()))
        else:
            raise ValueError
    except Unavailable as exc:
        print(exc)
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        print('경기 결과 구조 미확인. 기존 결과 요약 유지.')
