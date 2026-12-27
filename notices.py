"""Translate explicit Live Client events only. No guessing from an incomplete log."""
GROUPS=('첫 킬','더블 킬','트리플 킬','쿼드라 킬','펜타 킬','에이스','억제기 파괴','드래곤 영혼')
STREAK={2:GROUPS[1],3:GROUPS[2],4:GROUPS[3],5:GROUPS[4]}


def recent(events,now,lookup,complete):
    from spectator import champion_name, champion_icon, player_for, SIDES
    result=[]
    dragons=[0,0]
    seen=set()
    for e in events:
        kind=e.get('EventName')
        if kind not in ('FirstBlood','Multikill','Ace','InhibKilled','DragonKill'):
            continue
        at=e['EventTime']
        if at>now:
            continue
        player=player_for(lookup,e.get('KillerName') or e.get('Acer') or e.get('Recipient') or '')
        team=player['team'] if player else e.get('KillerTeam') or e.get('AcingTeam')
        side=SIDES.index(team) if team in SIDES else 0 if team==100 else 1 if team==200 else None
        if kind=='DragonKill':
            if not complete or side is None or e.get('DragonType') not in ('Air','Earth','Water','Fire','Hextech','Chemtech'):
                continue
            dragons[side]+=1
            if dragons[side]!=4:
                continue
            text=GROUPS[-1]
        elif kind=='Multikill':
            count=e.get('KillStreak')
            if type(count) is not int or count not in STREAK:
                continue
            text=STREAK[count]
        else:
            text={'InhibKilled':'억제기 파괴','Ace':'에이스','FirstBlood':'첫 킬'}[kind]
        if now-at>=5:
            continue
        name=champion_name(player)
        key=(text,side,name,str(e.get('InhibKilled','')))
        if key in seen:
            continue
        seen.add(key)
        result.append(dict(at=at,text=text,side=side,champion=name,icon=champion_icon(player)))
    return result[::-1]


def show_options(root, server):
    import tkinter as tk
    from tkinter import ttk
    win=tk.Toplevel(root)
    win.title('경기 알림 설정')
    def update():
        server.muted=frozenset(k for k,v in flags.items() if not v.get())
    flags={k:tk.BooleanVar(win,k not in server.muted) for k in GROUPS}
    for i,(label,value) in enumerate(flags.items()):
        ttk.Checkbutton(win,text=label,variable=value,command=update).grid(
            row=i//2,column=i%2,padx=14,pady=8,sticky='w')
