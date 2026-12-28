"""Review evidence, never automatically select a winner."""
from tkinter import ttk, messagebox
import tkinter as tk

ROLES=('TOP','JUNGLE','MIDDLE','BOTTOM','UTILITY')


def shortlist(teams):
    # Compare within role, then rank by number of advantages, not a made-up score.
    if not teams or len(teams)!=2 or any(not 1<=len(t)<=5 for t in teams):
        return []
    grouped=[{p.get('role'):p for p in team} for team in teams]
    if any(len(g)!=len(t) or not set(g).issubset(ROLES) for g,t in zip(grouped,teams)):
        return []
    output=[]
    for role in ROLES:
        if any(role not in team for team in grouped):
            continue
        for side in (0,1):
            row,other=grouped[side][role],grouped[1-side][role]
            keys={'TOP':('gold','deaths'),'JUNGLE':('participation','objectives'),
                  'MIDDLE':('damage','gold'),'BOTTOM':('damage','cs'),
                  'UTILITY':('assists','vision')}[role]
            if any(p.get(k) is None for p in (row,other) for k in keys):
                return []
            if all((row[k]<other[k] if k=='deaths' else row[k]>other[k]) for k in keys):
                output.append((side,row['name'],role))
    return output if len(output)==3 else []


def panel(root,state):
    labels,result=state.mvp_context()
    if not result:
        messagebox.showinfo('MVP','경기 결과를 먼저 확정하세요.',parent=root)
        return
    teams=result.get('stats')
    win=tk.Toplevel(root)
    win.title('MVP 운영진 검토')
    frame=ttk.Frame(win,padding=15)
    frame.pack()
    picks=shortlist(teams)
    ttk.Label(frame,text='후보 3명 · '+', '.join(x[1] for x in picks) if picks
              else '직접 선정 · 통계가 충분하지 않거나 후보가 3명으로 좁혀지지 않았습니다.').grid(
                  row=0,columnspan=3,pady=6)
    side=tk.IntVar(win,0)
    for index,label in enumerate(labels[:2]):
        ttk.Radiobutton(frame,text=label,variable=side,value=index).grid(row=1,column=index)
    fields=[]
    for i,key in enumerate(('선수 표시명','포지션','선정 근거','K/D/A (선택)'),2):
        ttk.Label(frame,text=key).grid(row=i,column=0,sticky='w')
        entry=ttk.Entry(frame,width=40)
        entry.grid(row=i,column=1,columnspan=2,pady=3)
        fields.append(entry)
    def choose(team,p):
        side.set(team)
        for field,value in zip(fields,[p['name'],p.get('role') or '',
                f"피해량 {p['damage']} · 골드 {p['gold']}",
                f"{p['kills']}/{p['deaths']}/{p['assists']}"]):
            field.delete(0,'end')
            field.insert(0,value)
    for i,team in enumerate(teams or []):
        for j,p in enumerate(team):
            ttk.Button(frame,text=f"{p['name']}  {p['kills']}/{p['deaths']}/{p['assists']}",
                       command=lambda i=i,p=p:choose(i,p)).grid(row=7+j,column=i,sticky='ew')
    def publish():
        name,role,note,kda=[f.get().strip() for f in fields]
        if not all((name,role,note)) or max(len(name),len(role),len(kda))>32 or len(note)>80:
            messagebox.showerror('입력 확인','표시명·포지션·근거를 확인하세요. 근거는 80자 이내입니다.',parent=win)
            return
        team=labels[side.get()]
        if messagebox.askyesno('MVP 확정',f'{team} / {role} / {name} 표시를 확정할까요?',parent=win):
            if state.choose_mvp(result,dict(name=name,team=team,role=role,note=note,kda=kda)):
                win.destroy()
            else:
                messagebox.showerror('결과 변경','결과가 변경됐습니다. 다시 열어 주세요.',parent=win)
    ttk.Button(frame,text='MVP 장면 반영',command=publish).grid(row=12,columnspan=3,pady=8)
