"""Only completed picks/bans are eligible. Never export identities or hovers."""
import json
from local_client import read, Unavailable


def snapshot(session):
    teams={}
    cells={}
    for field in ('myTeam','theirTeam'):
        rows=session[field]
        if len(rows)!=5:
            raise ValueError
        for index,p in enumerate(rows):
            cell=p['cellId']
            team=p['team']
            if team not in (100,200) or type(cell) is not int or cell in cells:
                raise ValueError
            if team!=rows[0]['team']:
                raise ValueError
            cells[cell]=(team,index)
        teams[team]=rows
    if len(teams)!=2:
        raise ValueError
    slots=[None]*20
    bans={100:0,200:0}
    for group in session['actions']:
        for a in group:
            action=a.get('type')
            if action not in ('pick','ban'):
                continue
            team,index=cells[a['actorCellId']]
            start=0 if team==100 else 5
            if action=='ban':
                index=bans[team]
                bans[team]+=1
                if index>=5:
                    raise ValueError
                start+=10
            if a.get('completed') is not True:
                continue
            value=a.get('championId')
            if type(value) is not int:
                raise ValueError
            if action=='pick':
                # Follow a swap only for an already locked player.
                value=teams[team][index].get('championId') or value
            if type(value) is not int or value<0:
                raise ValueError
            slots[start+index]=value or ('-' if action=='ban' else None)
    ids=[v for v in slots if isinstance(v,int)]
    if len(ids)!=len(set(ids)):
        raise ValueError
    timer=session.get('timer') or {}
    left=timer.get('adjustedTimeLeftInPhase')
    return slots, left if type(left) is int and left>=0 else None


def report():
    slots,left=snapshot(read('draft'))
    return dict(bluePicks=sum(map(bool,slots[:5])),redPicks=sum(map(bool,slots[5:10])),
                blueBans=sum(map(bool,slots[10:15])),redBans=sum(map(bool,slots[15:])),
                remainingMs=left)


if __name__=='__main__':
    try:
        print(json.dumps(report()))
    except Unavailable as exc:
        print(exc)
    except (ValueError,KeyError,TypeError,AttributeError,IndexError):
        print('양 팀 5명 및 세션 구조 미확인. 수동 밴픽 유지.')
