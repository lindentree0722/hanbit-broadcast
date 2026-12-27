"""Optional observation. Only the existing operator action publishes slots."""
from queue import SimpleQueue
from threading import Thread
from tkinter import ttk
from local_client import read, Unavailable
from draft_probe import snapshot


def preview():
    slots, left = snapshot(read('draft'))
    names = {p['id']:p['name'] for p in read('champions') if p.get('id',0)>0}
    values = [names[v] if isinstance(v,int) else v or '' for v in slots]
    if any(not isinstance(v,str) or len(v)>32 for v in values):
        raise ValueError
    return values,left


def attach(win, panel, fields, status):
    queue = SimpleQueue()
    def worker():
        try:
            queue.put(preview())
        except (Unavailable,ValueError,TypeError,KeyError,IndexError,AttributeError):
            queue.put(None)

    def poll(initial):
        if queue.empty():
            win.after(100,poll,initial)
            return
        button.config(state='normal')
        result=queue.get()
        if result is None or not any(result[0]):
            status.set('확정 밴픽 미수신 · 기존 입력 유지')
        elif [f.get() for f in fields]!=initial:
            status.set('조회 중 입력 변경 · 수동 입력 유지')
        else:
            values, left=result
            for field,value in zip(fields,values):
                if value:
                    field.set(value)
            status.set('확정 선택만 불러옴 · 양 팀 확인 후 반영'+
                       (f' · 조회 시 {left//1000}초' if left is not None else ''))

    def start():
        initial=[f.get() for f in fields]
        button.config(state='disabled')
        Thread(target=worker,daemon=True).start()
        win.after(100,poll,initial)

    button=ttk.Button(panel,text='확정 픽·밴 불러오기',command=start)
    button.grid(row=9,column=1,columnspan=4,sticky='ew',pady=6)
