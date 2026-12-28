"""Quick operator assignment for missing Baron events or team data."""
from math import floor


def assign(server, team):
    snap=server.state.snapshot(include_hud=True)
    view=server.timeline.snapshot()
    if not snap['output'] or view['cue'] or view['replay']:
        raise ValueError('라이브 경기 화면에서 사용하세요.')
    gen,now=snap['generation'],snap['output']['clock']
    edits=server.http.edits
    fields=edits.read(gen)
    fields.pop('baronType',None)
    fields.pop('baron',None)
    if team:
        at=(snap.get('hud') or {}).get('baronAt')
        status=getattr(server.http,'baron_status',None)
        if at is None and status and status[0]==gen and abs(status[1]-now)<=2:
            at=status[2]
        if at is None or not 0<=now-floor(at)<180:
            at=now
        fields.update(baronType=team,baron=str(180-now+floor(at)))
    edits.apply(gen,now,fields,restart=('baron',))


def attach(parent,server):
    from tkinter import ttk,messagebox
    row=ttk.Frame(parent)
    row.grid(row=6,columnspan=3,sticky='ew',pady=4)
    ttk.Label(row,text='바론 버프').pack(side='left')
    def click(team):
        try:
            assign(server,team)
        except ValueError as exc:
            messagebox.showinfo('바론 버프',str(exc),parent=parent)
    for team in ('블루','레드',None):
        ttk.Button(row,text=team or '자동',width=6,command=lambda t=team:click(t)).pack(side='left',padx=3)
    ttk.Label(row,text='처치 기록 없으면 3분 시작').pack(side='left')
