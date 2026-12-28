"""Quick operator assignment for missing Baron events or team data."""
from math import floor


def assign(server, team, kind="baron"):
    if kind not in ("baron","elder"):
        raise ValueError("잘못된 버프 종류")
    duration = 180 if kind == "baron" else 150
    snap=server.state.snapshot(include_hud=True)
    view=server.timeline.snapshot()
    if not snap['output'] or view['cue'] or view['replay']:
        raise ValueError('라이브 경기 화면에서 사용하세요.')
    gen,now=snap['generation'],snap['output']['clock']
    edits=server.http.edits
    fields=edits.read(gen)
    fields.pop(kind+'Type',None)
    fields.pop(kind,None)
    if team == '없음':
        fields[kind+'Type']=team
    elif team:
        at=(snap.get('hud') or {}).get('baronAt') if kind == 'baron' else ((snap.get('hud') or {}).get('elderBuff') or {}).get('at')
        status=getattr(server.http,'baron_status',None)
        if kind == 'baron' and at is None and status and status[0]==gen and abs(status[1]-now)<=2:
            at=status[2]
        if at is None or not 0<=now-floor(at)<duration:
            at=now
        fields.update({kind+'Type':team,kind:str(duration-now+floor(at))})
    edits.apply(gen,now,fields,restart=(kind,))


def attach(parent,server):
    from tkinter import ttk,messagebox
    def click(kind,team):
        try:
            assign(server,team,kind)
        except ValueError as exc:
            messagebox.showinfo('버프 보정',str(exc),parent=parent)
    for index,(kind,title,duration) in enumerate((('baron','내셔 남작 버프','3분'),('elder','장로 버프','2분 30초'))):
        row=ttk.Frame(parent)
        row.grid(row=6+index,columnspan=3,sticky='ew',pady=4)
        ttk.Label(row,text=title).pack(side='left')
        for team in ('블루','레드','없음',None):
            ttk.Button(row,text=team or '자동',width=6,command=lambda k=kind,t=team:click(k,t)).pack(side='left',padx=3)
        ttk.Label(row,text='기록 없으면 '+duration+' 시작').pack(side='left')
