from threading import Thread
from queue import SimpleQueue
from tkinter import ttk
from local_client import read, Unavailable
from postgame_probe import summarize


def load_stats():
    teams=summarize(read('result'))
    catalog={p['id']:p['name'] for p in read('champions') if p.get('id',0)>0}
    for team in teams:
        for row in team:
            row['name']=catalog[row['champion']][:24]
            if any(row[k] is None for k in ('kills','deaths','assists','damage','gold')):
                raise ValueError
    return teams


def matches(teams,values,lineup=None):
    if lineup is not None:
        if len(lineup)!=2 or len(teams)!=2:
            return False
        for side,rows in enumerate(lineup):
            observed=sorted(p['champ'].replace(' ','').casefold() for p in rows)
            imported=sorted(p['name'].replace(' ','').casefold() for p in teams[side])
            if observed!=imported:
                return False
    return [sum(p['kills'] for p in t) for t in teams]==[values['blue_kills'],values['red_kills']]


def attach(win,panel):
    queue=SimpleQueue()
    selected=[]
    def worker():
        try:
            queue.put(load_stats())
        except (Unavailable,ValueError,KeyError,TypeError,AttributeError,IndexError):
            queue.put(None)

    def poll():
        if queue.empty():
            win.after(100,poll)
            return
        button.config(state='normal')
        teams=queue.get()
        if teams:
            selected.extend(teams)
            label.config(text='\n'.join(' · '.join(p['name'] for p in team) for team in teams))
            button.config(text='통계 제외')
        else:
            label.config(text='10명 통계 미확인 · 기본 요약 사용')

    def start():
        if selected:
            selected.clear()
            label.config(text='')
            button.config(text='종료 통계 가져오기')
            return
        button.config(state='disabled')
        Thread(target=worker,daemon=True).start()
        win.after(100,poll)

    button=ttk.Button(panel,text='종료 통계 가져오기',command=start)
    button.grid(row=6,columnspan=3,pady=6)
    label=ttk.Label(panel,text='')
    label.grid(row=7,columnspan=3)
    return selected
