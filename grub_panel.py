"""Small, immediate team-specific grub counter controls in the live tab."""


def available(snap, view):
    return bool(snap.get('output') and not snap.get('waiting')
                and not view.get('replay') and not view.get('cue'))


def change(server, side, delta):
    snap = server.state.snapshot(include_hud=True)
    if not available(snap,server.timeline.snapshot()):
        raise ValueError('경기 데이터 수신 후 라이브 화면에서 조작하세요.')
    gen = snap['generation']
    if gen != server.state.generation():
        raise ValueError('경기가 변경됐습니다. 다시 시도하세요.')
    return server.http.edits.adjust_grubs(gen,snap['output']['clock'],
                                         snap['hud'],side,delta)


def attach(parent, server):
    import tkinter as tk
    from tkinter import ttk
    group=ttk.LabelFrame(parent,text='유충 획득 수 · 즉시 송출 반영',padding=8)
    group.grid(row=5,column=0,columnspan=3,sticky='ew',pady=(6,0))
    for column in (0,1):
        group.columnconfigure(column,weight=1)
    status=tk.StringVar()
    values=[tk.StringVar(),tk.StringVar()]
    buttons=[]
    generation=server.state.generation()
    def refresh(snap,view):
        nonlocal generation
        if generation != snap['generation']:
            generation=snap['generation']
            status.set('')
        counts=server.http.edits.grub_counts(snap['generation'],snap.get('hud'))
        for i,(count,locked) in enumerate(counts):
            shown='—' if count is None else str(count)
            values[i].set(f"{('블루','레드')[i]}  {shown}  ({'수동' if locked else '자동'})")
        state='normal' if available(snap,view) else 'disabled'
        for b in buttons:
            b.configure(state=state)
    def apply(side,delta):
        try:
            count,locked=change(server,side,delta)
            if locked:
                status.set(f"{('블루','레드')[side]} {count}마리 고정 · 자동 버튼으로 해제")
            else:
                status.set(f"{('블루','레드')[side]} 자동 집계 복귀")
        except ValueError as exc:
            status.set(str(exc))
        refresh(server.state.snapshot(include_hud=True),server.timeline.snapshot())
    for i in (0,1):
        row=ttk.Frame(group)
        row.grid(row=0,column=i,sticky='ew',padx=6)
        ttk.Label(row,textvariable=values[i]).pack(side='top',anchor='w')
        for label,delta in (('−1',-1),('+1',1),('자동',None)):
            button=ttk.Button(row,text=label,width=5,command=lambda s=i,d=delta:apply(s,d))
            button.pack(side='left',padx=(0,4),pady=3)
            buttons.append(button)
    ttk.Label(group,textvariable=status).grid(row=1,columnspan=2,sticky='w')
    refresh(server.state.snapshot(include_hud=True),server.timeline.snapshot())
    return refresh
