import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from countdown import parse_time


def open_countdown(root, manager):
    win = tk.Toplevel(root)
    win.title('대기 화면 · 카운트다운')
    panel = ttk.Frame(win, padding=18)
    panel.pack()
    status = tk.StringVar(win)
    ttk.Label(panel, textvariable=status, font=('Malgun Gothic',13,'bold')).grid(
        row=0,columnspan=6,pady=10)

    def change(action, value=None):
        try:
            if action in ('start','target'):
                value = parse_time(value.get(),action=='target')
            manager.change(action,value)
        except (ValueError,OSError) as exc:
            messagebox.showerror('시간 설정 실패',str(exc),parent=win)

    def button(row, col, width, label, action, value=None):
        ttk.Button(panel,text=label,command=lambda: change(action,value)).grid(
            row=row,column=col,columnspan=width,sticky='ew',padx=2,pady=4)

    for row,label,action,initial in ((1,'남은 시간 (MM:SS)','start','05:00'),
                                    (2,'오늘 PC 시각 (HH:MM)','target','')):
        ttk.Label(panel,text=label).grid(row=row,columnspan=2,sticky='w')
        field=ttk.Entry(panel,width=12)
        field.grid(row=row,column=2,columnspan=2)
        field.insert(0,initial)
        button(row,4,2,'설정 후 시작',action,field)
    for i,(label,action) in enumerate([('일시정지','pause'),('재개','resume'),('초기화','reset')]):
        button(3,i*2,2,label,action)
    for i,n in enumerate((-300,-60,-10,10,60,300)):
        button(4,i,1,f'{n//60:+}분' if abs(n)>=60 else f'{n:+}초','adjust',n)
    button(5,0,3,'시간 표시 / 숨김','toggle')
    button(5,3,3,'경기 지연 안내','delay')
    ttk.Label(panel,text='시작 및 지연 안내는 즉시 표시됩니다. OBS 장면은 직접 전환하세요.').grid(row=6,columnspan=6,pady=8)

    def tick():
        s=manager.snapshot()
        m,r=divmod(s['remaining_seconds'],60)
        target=datetime.fromtimestamp(s['target_at']).strftime(' → %H:%M:%S') if s['target_at'] else ''
        status.set(('표시' if s['visible'] else '숨김')+f"  ·  {s['label']}  {m:02}:{r:02}{target}")
        win.after(250,tick)
    tick()
