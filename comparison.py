"""Sanitized, role-aligned comparison and optional manual team gold samples."""
from threading import Lock
from time import monotonic

ROLES=('TOP','JUNGLE','MIDDLE','BOTTOM','UTILITY')


def lineup(players):
    teams=[]
    for side in ('ORDER','CHAOS'):
        group=[p for p in players if p.get('team')==side]
        if len(group)!=5:
            return None
        group.sort(key=lambda p:ROLES.index(p['position']) if p.get('position') in ROLES else 5)
        rows=[]
        for p in group:
            scores=p.get('scores') or {}
            if not isinstance(scores,dict): return None
            fields=[scores.get(k) for k in ('kills','deaths','assists','creepScore')]
            if any(type(n) is not int or n<0 for n in fields):
                return None
            inventory=p.get('items')
            if not isinstance(inventory,list):
                return None
            items=[i['itemID'] for i in inventory if isinstance(i,dict)
                   and type(i.get('itemID')) is int and 0<i['itemID']<100000]
            name=p.get('championName')
            if not isinstance(name,str) or not name:
                return None
            pos=p.get('position')
            gold=p.get('totalGold')
            rows.append(dict(champ=name[:24],role=pos if pos in ROLES else None,
                             gold=gold if type(gold) is int and gold>=0 else None,
                             kda='/'.join(map(str,fields[:3])),cs=fields[3],items=items[:7]))
        teams.append(rows)
    return teams


class Comparison:
    def __init__(self,clock=monotonic):
        self.clock=clock
        self.lock=Lock()
        self.reset()

    def reset(self):
        self.until=0
        self.match=None
        self.points=[]

    def update(self,snap,gold=None,show=False):
        if not snap.get('output') or snap['mode']!='auto':
            raise ValueError('자동 점수 연결 후 사용하세요.')
        if gold is not None and (len(gold)!=2 or any(type(v) is not int or not 0<v<=999999 for v in gold)):
            raise ValueError('두 팀 골드를 정수로 입력하세요.')
        with self.lock:
            match=(snap['generation'],tuple(snap['labels']))
            if match!=self.match:
                self.reset()
                self.match=match
            if gold is not None:
                at=snap['output']['clock']
                if self.points and (at<self.points[-1][0] or any(a<b for a,b in zip(gold,self.points[-1][1:]))):
                    raise ValueError('이전 기록보다 시간 또는 골드가 감소했습니다.')
                if self.points and at==self.points[-1][0]:
                    self.points.pop()
                self.points.append([at,*gold])
                self.points=self.points[-120:]
            self.until=self.clock()+12 if show else 0

    def project(self,snap,hud,effects):
        if not hud:
            return hud
        clean=dict(hud)
        teams=clean.pop('lineup',None)
        with self.lock:
            if (effects.get('cue') or effects.get('replay') or not snap.get('output')
                    or self.match!=(snap['generation'],tuple(snap['labels']))):
                return clean
            now=snap['output']['clock']
            points=[row for row in self.points if row[0]<=now]
            if points and now-points[-1][0]<=30 and None in clean.get('gold',[None,None]):
                clean['manualGold']=points[-1]
            if self.clock()<self.until and (teams or points):
                clean['comparison']=dict(teams=teams,points=points)
        return clean


def panel(root,server):
    import tkinter as tk
    from tkinter import ttk,messagebox
    win=tk.Toplevel(root)
    win.title('경기 비교 · 수동 골드')
    entries=[]
    for i,label in enumerate(('블루 골드','레드 골드')):
        ttk.Label(win,text=label).grid(row=0,column=i,padx=12,pady=6)
        entry=ttk.Entry(win,width=18)
        entry.grid(row=1,column=i,padx=12)
        entries.append(entry)

    def apply(save=False,show=False):
        try:
            if server.timeline.snapshot()['replay']:
                raise ValueError('라이브 복귀 후 사용하세요.')
            gold=[int(e.get()) for e in entries] if save else None
            server.http.compare.update(server.state.snapshot(include_hud=True),gold,show)
            status.config(text='12초 표시' if show else '기록 완료' if save else '숨김')
        except ValueError as exc:
            messagebox.showerror('확인',str(exc),parent=win)
    ttk.Button(win,text='골드 기록',command=lambda:apply(True)).grid(row=2,columnspan=2,pady=8)
    ttk.Button(win,text='비교 12초 표시',command=lambda:apply(show=True)).grid(row=3,column=0)
    ttk.Button(win,text='숨김',command=apply).grid(row=3,column=1)
    status=ttk.Label(win,text='골드 단위로 입력 · 예 32500')
    status.grid(row=4,columnspan=2,pady=8)
