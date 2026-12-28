"""Keep live previews separate from confirmed picks and diagnostic reports."""
import json
from local_client import read, Unavailable


def snapshot(session, *, previews=None):
    teams={}
    cells={}
    groups=[session[field] for field in ('myTeam','theirTeam')]
    if any(not isinstance(g,list) or len(g)>5 for g in groups) or not any(groups):
        raise ValueError('팀 인원 확인 실패')
    for rows in groups:
        if not rows:
            continue
        ids=[p['cellId'] for p in rows]
        if any(type(i) is not int or i<0 for i in ids):
            raise ValueError('셀 번호 확인 실패')
        explicit={p.get('team') for p in rows if p.get('team') not in (None,0)}
        if len(explicit)>1 or not explicit.issubset({100,200}):
            raise ValueError('팀 구분 확인 실패')
        # Infer only when both teams occupy separate standard cell ranges.
        team=next(iter(explicit),None)
        if team is None:
            if not all(groups):
                raise ValueError('팀 정보 없음')
            if all(i<5 for i in ids):
                team=100
            elif all(5<=i<10 for i in ids):
                team=200
        if team not in (100,200) or team in teams:
            raise ValueError('진영 불명확')
        for index,cell in enumerate(ids):
            if cell in cells:
                raise ValueError('셀 번호 중복')
            cells[cell]=(team,index)
        teams[team]=rows
    slots=[None]*20
    bans={100:0,200:0}
    for group in session['actions']:
        for a in group:
            action=a.get('type')
            if action not in ('pick','ban'):
                continue
            actor=a.get('actorCellId')
            if type(actor) is not int or actor not in cells:
                if a.get('completed') is not True:
                    continue
                raise ValueError('확정 액션의 선수 정보 없음')
            team,index=cells[actor]
            start=0 if team==100 else 5
            if action=='ban':
                index=bans[team]
                bans[team]+=1
                if index>=5:
                    raise ValueError('팀별 밴 5개 초과')
                start+=10
            if a.get('completed') is not True:
                candidate = a.get('championId')
                if (previews is not None and action == 'pick' and type(actor) is int
                        and a.get('completed') is False and a.get('isInProgress') is True
                        and type(candidate) is int and 0 < candidate < 100000):
                    previews[start+index] = candidate
                continue
            value=a.get('championId')
            if type(value) is not int:
                raise ValueError('확정 챔피언 ID 누락')
            if action=='pick':
                # Follow a swap only for an already locked player.
                value=teams[team][index].get('championId') or value
            if action=='ban' and value==-1:
                value=0
            if type(value) is not int or value<0:
                raise ValueError('확정 챔피언 ID 오류')
            slots[start+index]=value or ('-' if action=='ban' else None)
    ids=[v for v in slots if isinstance(v,int)]
    if len(ids)!=len(set(ids)):
        raise ValueError('확정 챔피언 중복')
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
        print('밴픽 세션 구조 미확인. 수동 밴픽 유지.')
