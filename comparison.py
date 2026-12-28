"""Sanitized, role-aligned comparison and optional manual team gold samples."""
from threading import Lock
from time import monotonic

ROLES=('TOP','JUNGLE','MIDDLE','BOTTOM','UTILITY')


def lineup(players):
    from spectator import champion_icon
    from roster import sizes
    try:
        sizes(players)
    except ValueError:
        return None
    teams=[]
    for side in ('ORDER','CHAOS'):
        group=[p for p in players if p.get('team')==side]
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
            rows.append(dict(champ=name[:24],icon=champion_icon(p),role=pos if pos in ROLES else None,
                             gold=gold if type(gold) is int and gold>=0 else None,
                             kda='/'.join(map(str,fields[:3])),cs=fields[3],items=items[:7]))
        teams.append(rows)
    return teams


class Comparison:
    def __init__(self,clock=monotonic):
        self.clock=clock
        self.lock=Lock()
        self.auto=False
        self.reset()

    def reset(self):
        self.compact=False
        self.until=0
        self.match=None
        self.points=[]
        self.quiet=None
        self.previous=None
        self.visible=False
        self.sample=None

    def automatic(self, enabled):
        with self.lock:
            self.auto=enabled
            self.until=0
            self.visible=False
            self.previous=self.quiet=self.sample=None

    def observe(self, generation, danger):
        with self.lock:
            if self.auto:
                self.sample=(generation,self.clock(),danger)
                if danger:
                    self.quiet=None

    def calm(self, snap, clean, teams):
        frame=snap['output']
        tick=frame['clock']
        score=(frame.get('blue_kills'),frame.get('red_kills'))
        prev=self.previous
        self.previous=(tick,score)
        if (not teams or snap['mode']!='auto' or not self.sample
                or self.sample[0]!=snap['generation'] or self.clock()-self.sample[1]>1
                or self.sample[2] or clean.get('feed')):
            self.quiet=None
            return False
        if (self.quiet is None or not prev or not 0<=tick-prev[0]<=3 or prev[1]!=score):
            self.quiet=tick
        return tick-self.quiet>=5

    def hide(self, *, temporary=False):
        with self.lock:
            self.until=0
            self.quiet=self.previous=self.sample=None
            self.visible=False
            if not temporary:
                self.auto=False

    def kda_active(self):
        with self.lock:
            return self.visible if self.auto else self.compact and self.until > self.clock()

    def toggle_kda(self,server):
        with self.lock:
            if self.auto and self.visible:
                self.auto=self.visible=False
                self.until=0
                return
            if self.compact and self.until > self.clock():
                self.until=0
                return
        effects=server.timeline.snapshot()
        snap=server.state.snapshot(include_hud=True)
        if effects.get('replay') or effects.get('cue'):
            raise ValueError('라이브 복귀 후 호출하세요.')
        if not (snap.get('hud') or {}).get('lineup'):
            raise ValueError('참가 선수 정보 수신 후 다시 호출하세요.')
        self.update(snap,show=True,compact=True)

    def update(self,snap,gold=None,show=False,compact=False):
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
            if show:
                self.auto=False
                self.compact=compact
                self.until=float('inf') if compact else self.clock()+10

    def project(self,snap,hud,effects):
        if not hud or not snap.get('output') or effects.get('replay') or effects.get('cue'):
            self.hide(temporary=True)
            return hud and {k:v for k,v in hud.items() if k!='lineup'}
        clean=dict(hud)
        teams=clean.pop('lineup',None)
        with self.lock:
            if self.auto and self.match!=(snap['generation'],tuple(snap['labels'])):
                sample=self.sample
                self.reset()
                self.sample=sample
                self.match=(snap['generation'],tuple(snap['labels']))
            if self.match!=(snap['generation'],tuple(snap['labels'])):
                self.until=0
                return clean
            if self.compact and not teams:
                self.until=0
            now=snap['output']['clock']
            points=[row for row in self.points if row[0]<=now]
            if points and now-points[-1][0]<=30 and None in clean.get('gold',[None,None]):
                clean['manualGold']=points[-1]
            if self.auto:
                self.visible=self.calm(snap,clean,teams)
                if self.visible:
                    clean['comparison']=dict(teams=teams,points=[],compact=True)
            elif self.clock()<self.until and (teams or points):
                clean['comparison']=dict(teams=teams,points=[] if self.compact else points,compact=self.compact)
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
            if not save and not show:
                server.http.compare.hide()
                status.config(text='숨김')
                return
            if server.timeline.snapshot()['replay']:
                raise ValueError('라이브 복귀 후 사용하세요.')
            gold=[int(e.get()) for e in entries] if save else None
            server.http.compare.update(server.state.snapshot(include_hud=True),gold,show)
            status.config(text='10초 표시' if show else '기록 완료' if save else '숨김')
        except ValueError as exc:
            messagebox.showerror('확인',str(exc),parent=win)
    ttk.Button(win,text='골드 기록',command=lambda:apply(True)).grid(row=2,columnspan=2,pady=8)
    ttk.Button(win,text='비교 10초 표시',command=lambda:apply(show=True)).grid(row=3,column=0)
    ttk.Button(win,text='숨김',command=apply).grid(row=3,column=1)
    status=ttk.Label(win,text='골드 단위로 입력 · 예 32500')
    status.grid(row=4,columnspan=2,pady=8)


# Experimental coefficients, not verified patch rewards. One profile per patch.
# Rates model aggregate income. Never add inventory value to earned gold.
GOLD_PROFILES = {
    '16.24': dict(start=500, passive_from=110, passive=2.04,
                  cs=(20,22,20,20,18), kill=300, assist=75, tower=500,
                  support_rate=0.5, plate=125, baron=1500)
}


def estimate_gold(teams, towers, now, patch, bonuses=(0,0), profile=None):
    rates = profile or GOLD_PROFILES.get(patch)
    if (not rates or not teams or len(teams)!=2 or not towers or len(towers)!=2
            or len(teams[0])!=len(teams[1]) or not 1<=len(teams[0])<=5
            or any(type(n) is not int or not 0<=n<=11 for n in towers)):
        return None
    elapsed=max(0,now-rates['passive_from'])
    totals=[]
    for side,team in enumerate(teams):
        roles=[p['role'] for p in team]
        if len(set(roles))!=len(team) or any(r not in ROLES for r in roles):
            return None
        total=towers[side]*rates['tower']+bonuses[side]
        for p in team:
            kills,_,assists=map(int,p['kda'].split('/'))
            total+=rates['start']+elapsed*rates['passive']
            total+=p['cs']*rates['cs'][ROLES.index(p['role'])]
            total+=kills*rates['kill']+assists*rates['assist']
            if p['role']=='UTILITY':
                total+=elapsed*rates['support_rate']
        totals.append(round(total))
    return totals


def gold_accuracy(samples):
    """Pairs of estimated and independently measured team totals."""
    errors=[]
    correct=decided=0
    for estimated,actual in samples:
        if not estimated or not actual or None in (*estimated,*actual):
            continue
        errors.extend(abs(x-y) for x,y in zip(estimated,actual))
        if actual[0]!=actual[1]:
            decided+=1
            correct+=int((estimated[0]-estimated[1])*(actual[0]-actual[1])>0)
    return dict(samples=len(errors)//2,mae=sum(errors)/len(errors) if errors else None,
                leader=correct/decided if decided else None)
