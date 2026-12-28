"""Operator confirmation of a missing elemental kill. Never lock future totals."""
from score_editor import ELEMENTS


def credit(rows, observed, credits, now, side, kind):
    if now<300 or side not in (0,1) or kind not in list(ELEMENTS.values())[:6]:
        raise ValueError('원소 드래곤 종류와 경기 시간을 확인하세요.')
    nearby=[e for e in [*rows,*observed,*credits] if 0<=now-e['at']<=180]
    if any(e.get('side') is not None for e in nearby):
        raise ValueError('최근 용이 이미 집계됐습니다. 변경은 스코어보드 편집에서 하세요.')
    at=max((e['at'] for e in nearby),default=now)
    return (*credits,dict(at=at,side=side,element=kind))


def attach(panel, server):
    import tkinter as tk
    from tkinter import ttk
    row=ttk.Frame(panel)
    row.grid(row=19,columnspan=3,sticky='ew',pady=4)
    label=tk.StringVar()
    kind=tk.StringVar()
    ttk.Label(row,text='누락 용 1마리').pack(side='left')
    ttk.Combobox(row,state='readonly',values=list(ELEMENTS)[:6],textvariable=kind,width=10).pack(side='left')
    def apply(side):
        snap=server.state.snapshot(include_hud=True)
        g=snap['generation']
        view=server.timeline.snapshot()
        status=getattr(server.http,'drake_status',None)
        if (snap['mode']!='auto' or not snap['fresh'] or not snap['output'] or view['cue']
            or view['replay'] or not status or status[0]!=g or abs(status[1]-snap['frame']['clock'])>2):
            label.set('라이브 자동 수집과 OBS 경기 화면을 확인하세요.')
            return
        if any('dragons'+i in server.http.edits.read(g) for i in '01'):
            label.set('스코어보드 편집에서 양 팀 획득 용을 자동으로 돌려주세요.')
            return
        old,rows=server.http.drake_credits
        rows=rows if old==g else ()
        if side is None:
            server.http.drake_credits=(g,rows[:-1])
            label.set('마지막 수동 추가 취소' if rows else '취소할 수동 추가 없음')
            return
        if any(len(t)>=4 for t in status[2]):
            label.set('영혼 획득 이후에는 추가할 수 없습니다.')
            return
        try:
            updated=credit(status[3],status[4],rows,snap['frame']['clock'],side,ELEMENTS.get(kind.get()))
        except ValueError as exc:
            label.set(str(exc))
            return
        server.http.drake_credits=(g,updated)
        label.set(('블루','레드')[side]+' '+kind.get()+' 추가 · 자동 집계 유지')
    for side,title in [(0,'블루 +1'),(1,'레드 +1'),(None,'추가 취소')]:
        ttk.Button(row,text=title,command=lambda s=side:apply(s)).pack(side='left',padx=3)
    ttk.Label(panel,textvariable=label).grid(row=20,columnspan=3,sticky='w')
    info=tk.StringVar()
    ttk.Label(panel,textvariable=info).grid(row=21,columnspan=3,sticky='w')
    def update():
        snap=server.state.snapshot(include_hud=True)
        g=snap['generation']
        api=(snap.get('hud') or {}).get('drakeRows',[])
        sample=server.http.vision
        ocr=len(sample[2].get('drakeRows',[])) if sample and sample[3]==g else '대기'
        status=getattr(server.http,'drake_status',None)
        output='대기'
        if status and status[0]==g and snap['output'] and abs(status[1]-snap['frame']['clock'])<=2:
            output=' / '.join(str(len(t)) for t in status[2])
        locked=server.http.edits.read(g)
        flags=' · 수동 고정' if any('dragons'+i in locked for i in '01') else ''
        info.set(f"용 기록  API {len(api)}건 (팀 미확인 {sum(e.get('side') is None for e in api)})  ·  OCR {ocr}  ·  송출 블루 / 레드 {output}{flags}")
        panel.after(600,update)
    update()
