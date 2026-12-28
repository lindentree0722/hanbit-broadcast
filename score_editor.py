"""Session-scoped, display-only edits. No changes to collected match evidence."""
from threading import RLock

ELEMENTS = dict(zip("바람 바다 대지 화염 화학공학 마법공학 장로 용".split(),
                    "Air Water Earth Fire Chemtech Hextech Elder drake".split()))
PITS = dict(유충="grubs", 전령="herald", 바론="baron")
LIMITS = dict(kills=999, gold=999999, towers=11, grubs=6, clock=86400,
              dragon=360, pit=1200, elder=150, baron=180)
FIELDS = dict(name="팀명", kills="킬", gold="골드", towers="포탑", grubs="유충",
              dragons="획득 용", clock="경기 시간", dragon="다음 용", pit="상단 오브젝트", elder="장로 버프", baron="바론 버프")
CHOICES = dict(dragon=ELEMENTS, pit=PITS, elder=("블루","레드","없음"), baron=("블루","레드","없음"))


def parse(key, raw):
    field = key.rstrip("01")
    if field == 'name':
        if len(raw)>64:
            raise ValueError("팀명은 64자까지 입력하세요.")
        return raw
    if field == 'dragons':
        if raw == "없음":
            return []
        parts = raw.split()
        if len(parts)>4 or any(x not in list(ELEMENTS)[:6] for x in parts):
            raise ValueError("획득 용은 원소 이름을 최대 4개까지 띄어 쓰세요.")
        return [ELEMENTS[x] for x in parts]
    if field.endswith("Type"):
        if raw not in CHOICES[field[:-4]]:
            raise ValueError("종류를 확인하세요.")
        return raw
    if ":" in raw and field in ("clock","dragon","pit","elder","baron"):
        m,_,s = raw.partition(":")
        if not m.isdecimal() or not s.isdecimal() or int(s)>=60:
            raise ValueError("시간은 분:초 또는 초로 입력하세요.")
        raw = str(int(m)*60+int(s))
    if not raw.isdecimal() or int(raw)>LIMITS[field]:
        raise ValueError(f"{FIELDS[field]} 범위는 0~{LIMITS[field]}입니다.")
    return int(raw)


class Edits:
    def __init__(self):
        self.lock = RLock()
        self.state = (-1, {}, {}, {})

    def read(self, gen):
        with self.lock:
            g, raw, _, _ = self.state
            return raw.copy() if gen==g else {}

    def apply(self, gen, now, fields, *, restart=()):
        raw = {k:v.strip() for k,v in fields.items() if v.strip()}
        values = {k:parse(k,v) for k,v in raw.items()}
        if sum(len(values.get('dragons'+i,[])) for i in '01')>7:
            raise ValueError("양 팀이 동시에 영혼을 획득할 수 없습니다.")
        for key in ('elder','baron'):
            if values.get(key+'Type') in ('블루','레드') and key not in values:
                raise ValueError(FIELDS[key]+" 잔여 시간을 입력하세요.")
            if key in values and values.get(key+'Type') not in ('블루','레드'):
                raise ValueError(FIELDS[key]+" 보유 팀을 선택하세요.")
        with self.lock:
            g, _, old, anchors = self.state
            starts = {k:anchors[k] if gen==g and old.get(k)==v and k not in restart else now
                      for k,v in values.items() if k in ('clock','dragon','pit','elder','baron')}
            self.state = gen, raw, values, starts

    def grub_counts(self, gen, hud):
        """Actual display values and which sides are manually fixed."""
        raw = self.read(gen)
        auto = (hud or {}).get('grubs') or [None,None]
        return [(int(raw[key]) if key in raw else auto[i], key in raw)
                for i,key in enumerate(('grubs0','grubs1'))]

    def adjust_grubs(self, gen, now, hud, side, delta):
        """Patch just one side, retaining all other edits and timer anchors."""
        if side not in (0,1) or delta not in (-1,1,None):
            raise ValueError("유충 조작을 확인하세요.")
        key = 'grubs'+str(side)
        with self.lock:
            raw = self.read(gen)
            if delta is None:
                raw.pop(key,None)
            else:
                count,_ = self.grub_counts(gen,hud)[side]
                raw[key] = str(max(0,min(LIMITS['grubs'],(count or 0)+delta)))
            self.apply(gen,now,raw)
            return self.grub_counts(gen,hud)[side]

    def project(self, gen, score, hud):
        with self.lock:
            g, _, v, starts = self.state
        if not score or gen!=g or not v:
            return score,hud
        now = score['clock']
        def left(k):
            return max(0,v[k]-max(0,now-starts[k]))
        score = dict(score,labels=list(score['labels']))
        h = dict(hud or {})
        if 'clock' in v:
            score['clock'] = max(0,v['clock']+now-starts['clock'])
            for field in ('elderBuff','baronBuff'):
                if h.get(field):
                    buff=h[field]
                    h[field]=dict(buff,at=buff['at']+score['clock']-now)
            if 'baronAt' in h:
                h['baronAt'] += score['clock']-now
        for i,side in enumerate(('blue','red')):
            suffix=str(i)
            if 'name'+suffix in v:
                score['labels'][i]=v['name'+suffix]
            if 'kills'+suffix in v:
                score[side+'_kills']=v['kills'+suffix]
            for key in ('towers','gold','dragons','grubs'):
                if key+suffix in v:
                    pair=list(h.get(key) or ([[],[]] if key=='dragons' else [None,None]))
                    pair[i]=v[key+suffix]
                    h[key]=pair
        h['edited']=list(v)
        vision=dict(h.get('vision') or {})
        timers=dict(h.get('timers') or {})
        if 'dragonType' in v:
            vision['kind']=ELEMENTS[v['dragonType']]
            if v['dragonType']=='용' and '장로' in timers:
                timers['용']=timers.pop('장로')
        if 'dragon' in v:
            vision.update(dragon=left('dragon'),centered=False)
        if 'pitType' in v:
            vision['pit']=PITS[v['pitType']]
        if 'pit' in v:
            pit=vision.get('pit') or ('grubs' if vision.get('grubs') else 'herald' if vision.get('herald') else 'baron')
            vision.update(pit=pit)
            vision[pit]=left('pit')
        for key in ('elder','baron'):
            team=v.get(key+'Type')
            if key=='baron' and (team=="없음" or (team and left(key))):
                h.pop('baronAt',None)
            if team=='없음':
                h.pop(key+'Buff',None)
            elif key in v and left(key):
                h[key+'Buff']=dict(side=int(team=='레드'),at=score['clock']+left(key)-LIMITS[key])
        return score,dict(h,vision=vision,timers=timers)


def open_editor(parent,server):
    import tkinter as tk
    from tkinter import ttk,messagebox
    gen=server.state.generation()
    edits=server.http.edits
    saved=edits.read(gen)
    win=tk.Toplevel(parent)
    win.title("스코어보드 편집 · 송출 화면")
    win.transient(parent)
    pane=ttk.Frame(win,padding=14)
    pane.pack(fill='both',expand=True)
    variables={}
    status=tk.StringVar(value='빈칸은 자동 수집 · 입력 후 적용하면 송출 화면에 반영됩니다.')
    def label(text,r,c=0,span=1):
        ttk.Label(pane,text=text).grid(row=r,column=c,columnspan=span,sticky='w',pady=4)
    def field(key,r,c,options=None):
        box=ttk.Frame(pane)
        box.grid(row=r,column=c,padx=5,pady=3,sticky='ew')
        var=variables[key]=tk.StringVar(win,saved.get(key,''))
        if options:
            widget=ttk.Combobox(box,textvariable=var,width=17,state='readonly',values=['',*options])
        elif key.startswith('grubs'):
            def step(delta):
                value=var.get().strip()
                if not value:
                    snap=server.state.snapshot(include_hud=True)
                    if snap['generation'] != gen:
                        status.set('경기가 변경됐습니다. 창을 닫고 다시 여세요.')
                        return
                    base=(snap.get('hud') or {}).get('grubs') or [None,None]
                    value=str(base[int(key[-1])] or 0)
                if value.isdecimal() and len(value)<=2:
                    var.set(str(max(0,min(6,int(value)+delta))))
            ttk.Button(box,text='−1',width=4,command=lambda:step(-1)).pack(side='left')
            widget=ttk.Entry(box,textvariable=var,width=6,justify='center')
            ttk.Button(box,text='+1',width=4,command=lambda:step(1)).pack(side='left')
        elif key.startswith(('towers','kills')):
            widget=ttk.Spinbox(box,textvariable=var,width=17,from_=0,to=LIMITS[key[:-1]])
        else:
            widget=ttk.Entry(box,textvariable=var,width=20)
        widget.pack(side='left',expand=True,fill='x')
        def release():
            var.set('')
            for buff in ('elder','baron'):
                if key in (buff,buff+'Type'):
                    variables[buff].set('')
                    variables[buff+'Type'].set('')
        ttk.Button(box,text='자동',width=5,command=release).pack(side='left')
        if key in ('elderType','baronType'):
            widget.bind('<<ComboboxSelected>>',lambda e: variables[key[:-4]].set('') if var.get() in ('','없음') else None)
    label('블루팀',0,1)
    label('레드팀',0,2)
    for r,key in enumerate(('name','kills','gold','towers','grubs','dragons'),1):
        label(FIELDS[key],r)
        for i in (0,1):
            field(key+str(i),r,i+1)
    label('획득 용은 순서대로 띄어쓰기 · 예) 바람 화염 대지 대지   |   0개는 없음',7,0,3)
    label('바람 / 바다 / 대지 / 화염 / 화학공학 / 마법공학   ·   골드는 정수로 입력',8,0,3)
    label('경기 시간',9)
    field('clock',9,1)
    label('분:초 또는 초 · 경기 시간에 맞춰 진행',9,2)
    label('종류 / 보유 팀',10,1)
    label('남은 시간 (분:초 또는 초)',10,2)
    for r,key in enumerate(CHOICES,11):
        label(FIELDS[key],r)
        field(key+'Type',r,1,CHOICES[key])
        field(key,r,2)
    ttk.Label(pane,textvariable=status).grid(row=15,columnspan=3,sticky='w',pady=8)
    def save(clear=False):
        snap=server.state.snapshot(include_hud=True)
        view=server.timeline.snapshot()
        if gen!=snap['generation']:
            status.set('경기가 변경됐습니다. 창을 닫고 다시 여세요.')
            return
        if clear:
            if not messagebox.askyesno('편집 해제','이 창의 수동 보정을 모두 해제할까요?',parent=win):
                return
            for var in variables.values():
                var.set('')
        elif not snap['frame'] or view['replay'] or view['cue']:
            status.set('경기 데이터 수신 후 라이브 상태에서 적용하세요.')
            return
        try:
            edits.apply(gen,(snap['frame'] or {}).get('clock',0),{k:x.get() for k,x in variables.items()})
        except ValueError as exc:
            status.set(str(exc))
            return
        status.set(f'적용 완료 · 직접 지정 {len(edits.read(gen))}개 · 빈칸은 기존 데이터 사용')
    ttk.Button(pane,text='전체 보정 해제',command=lambda:save(True)).grid(row=16,column=0)
    ttk.Button(pane,text='닫기',command=win.destroy).grid(row=16,column=1,sticky='ew',padx=5)
    ttk.Button(pane,text='송출 화면에 적용',command=save).grid(row=16,column=2,sticky='ew',padx=5)
    win.bind('<Return>',lambda event:save())
    win.grab_set()
