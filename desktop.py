"""Local-only operator panel (Python/Tk, no OBS dependency)."""
import tkinter as tk
from tkinter import ttk, messagebox
from broadcast_state import BroadcastState, DEFAULT_LABELS
from scoreboard import BroadcastServer
from graphics_config import load
from obs_panel import OBSPanel
class Panel:
    def __init__(self, root, server):
        self.root, self.server = root, server
        self.state = server.state
        self.obs_panel = None
        root.title("Hanbit Broadcast — 운영 제어판")
        root.geometry("720x530")
        root.minsize(650, 480)
        outer = ttk.Frame(root, padding=20)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(1, weight=1)
        ttk.Label(outer, text="HANBIT BROADCAST", font=("Segoe UI", 18, "bold")).grid(
            row=0, columnspan=3, sticky="w", pady=(0, 8))
        self.status = tk.StringVar()
        self.live = tk.StringVar()
        ttk.Label(outer, textvariable=self.status).grid(row=1, columnspan=3, sticky="w")
        ttk.Label(outer, textvariable=self.live, font=("Segoe UI", 15, "bold")).grid(
            row=2, columnspan=3, sticky="w", pady=(8, 16))
        self.labels = [tk.StringVar(value=value) for value in self.state.snapshot()["labels"]]
        for i, (title, var) in enumerate(zip(("블루팀", "레드팀", "경기명"), self.labels), 3):
            ttk.Label(outer, text=title).grid(row=i, column=0, sticky="w", pady=3)
            ttk.Entry(outer, textvariable=var).grid(row=i, column=1, columnspan=2, sticky="ew", padx=(12, 0))
        ttk.Button(outer, text="팀·경기명 적용", command=self.apply_labels).grid(row=6, columnspan=3, sticky="e", pady=6)
        ttk.Separator(outer).grid(row=7, columnspan=3, sticky="ew", pady=10)
        self.manual = [tk.StringVar(value="") for _ in range(3)]
        for i, (title, var) in enumerate(zip(("블루 킬", "레드 킬", "게임 시간 (초)"), self.manual), 8):
            ttk.Label(outer, text=title).grid(row=i, column=0, sticky="w", pady=3)
            ttk.Entry(outer, textvariable=var).grid(row=i, column=1, sticky="ew", padx=12)
        ttk.Button(outer, text="현재 값 가져오기", command=self.copy_current).grid(row=8, column=2, sticky="ew")
        ttk.Button(outer, text="수동 점수 적용", command=self.apply_manual).grid(row=9, column=2, sticky="ew")
        ttk.Button(outer, text="점수판 자동 수집 재시작", command=self.reset).grid(row=10, column=2, sticky="ew")
        ttk.Button(outer, text="점수판 숨기기", command=lambda: self.state.hide()).grid(row=11, column=1, sticky="ew", padx=12, pady=10)
        ttk.Button(outer, text="점수판 표시", command=lambda: self.state.hide(False)).grid(row=11, column=2, sticky="ew")
        ttk.Label(outer, text="OBS 브라우저 소스 주소").grid(row=12, columnspan=3, sticky="w")
        self.address = tk.StringVar(value=server.address + "/")
        ttk.Entry(outer, textvariable=self.address, state="readonly").grid(
            row=13, columnspan=3, sticky="ew", pady=(3, 5))
        ttk.Button(outer, text="OBS 장면 관리", command=self.open_obs).grid(row=15, columnspan=3, sticky="ew", pady=8)
        ttk.Button(outer, text="궁극기 · 스펠 시간", command=self.cooldowns).grid(row=6,column=0,sticky="w")
        self.effects = tk.BooleanVar(root, True)
        ttk.Checkbutton(outer, text="롤 시간 이동 감지 · 전환 효과 및 REPLAY 표시",
                        variable=self.effects, command=lambda: server.timeline.enable(
                            self.effects.get())).grid(row=14, columnspan=3, sticky="w", pady=4)
        root.update_idletasks()
        root.minsize(650, max(480, outer.winfo_reqheight()))
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()

    def cooldowns(self):
        win = tk.Toplevel(self.root)
        win.title("선수별 남은 시간")
        ttk.Label(win, text="관전 화면에서 확인한 남은 초를 입력한 뒤 해당 버튼을 누르세요. 0은 삭제").grid(row=0,columnspan=5,padx=12,pady=8)
        seconds = tk.StringVar(value="0")
        ttk.Entry(win,textvariable=seconds).grid(row=1,columnspan=5)
        status = tk.StringVar()
        labels = []
        def enter(i, key):
            snap = self.state.snapshot(include_hud=True)
            if not snap['hud'] or self.server.timeline.snapshot()['replay']:
                status.set('자동 수집 중인 라이브 경기에서만 입력할 수 있어요.')
                return
            try:
                value = int(seconds.get())
                if not 0 <= value <= 900:
                    raise ValueError
            except ValueError:
                status.set('0~900 사이의 초를 입력하세요.')
                return
            self.server.cds.enter(snap['generation'],snap['frame']['clock'],i,key,value)
            status.set(f"{snap['hud']['players'][i]['name']} · {key} · {value}초")
        for i in range(10):
            name = tk.StringVar()
            labels.append(name)
            ttk.Label(win,textvariable=name,width=24).grid(row=i+2,column=0,padx=8,pady=3)
            for j, key in enumerate('RDF',1):
                ttk.Button(win,text=key,width=6,command=lambda i=i,k=key:enter(i,k)).grid(row=i+2,column=j)
        ttk.Label(win,textvariable=status).grid(row=12,columnspan=5,pady=8)
        def update():
            snap = self.state.snapshot(include_hud=True)
            for i,label in enumerate(labels):
                champ = snap['hud']['players'][i]['name'] if snap['hud'] else '—'
                label.set(('블루' if i<5 else '레드')+str(i%5+1)+'  '+champ)
            win.after(500,update)
        update()

    def open_obs(self):
        if self.obs_panel is None or self.obs_panel.closed:
            self.obs_panel = OBSPanel(self.root)
        else:
            self.obs_panel.win.lift()

    def apply_labels(self):
        try:
            self.state.set_labels([v.get() for v in self.labels])
        except ValueError as e:
            messagebox.showerror("입력 오류", str(e), parent=self.root)

    def copy_current(self):
        frame = self.state.snapshot()["frame"]
        if frame is None:
            messagebox.showinfo("점수판", "현재 사용할 수 있는 값이 없습니다.", parent=self.root)
            return
        for var, key in zip(self.manual, ("blue_kills", "red_kills", "clock")):
            var.set(str(frame[key]))

    def apply_manual(self):
        try:
            self.state.set_manual(dict(zip(("blue_kills", "red_kills", "clock"),
                                           [int(v.get()) for v in self.manual])))
        except ValueError:
            messagebox.showerror("입력 오류", "킬 0~999, 시간 0~86400초를 모두 입력하세요.", parent=self.root)

    def reset(self):
        if messagebox.askyesno("자동 복귀", "수동 값과 이전 자동 표본을 삭제하고 새 데이터를 받을까요?", parent=self.root):
            self.state.resume_auto()
            self.server.timeline.enable(self.effects.get())
            for var in self.manual:
                var.set("")

    def refresh(self):
        snap = self.state.snapshot()
        connection = "자동 데이터 수신 중" if snap["fresh"] else "자동 데이터 없음 / 지연 / 검증 실패"
        mode = "수동" if snap["mode"] == "manual" else "자동"
        output = "숨김" if snap["output"] is None else "표시"
        self.status.set(f"{connection}  |  {mode} 모드  |  점수판 {output}")
        frame = snap["frame"]
        if frame:
            minutes, seconds = divmod(frame["clock"], 60)
            self.live.set(f'{snap["labels"][0]}  {frame["blue_kills"]} : {frame["red_kills"]}  {snap["labels"][1]}  ·  {minutes:02}:{seconds:02}')
        else:
            self.live.set("— : —   ·   --:--")
        self.root.after(250, self.refresh)

    def close(self):
        if messagebox.askyesno("종료", "종료하면 중계 오버레이 서버도 중지됩니다. 종료할까요?", parent=self.root):
            if self.obs_panel is not None and not self.obs_panel.closed:
                self.obs_panel.close()
            self.root.destroy()


def main():
    root = tk.Tk()
    root.withdraw()
    config = load()
    labels = [config["teams"][0]["name"], config["teams"][1]["name"], config["stage"]] if config else DEFAULT_LABELS
    try:
        server = BroadcastServer(BroadcastState(labels))
    except OSError:
        messagebox.showerror("서버 시작 실패", "포트 8765 사용 중 또는 시작 실패. 기존 scoreboard.py 등을 종료한 뒤 다시 시작하세요.", parent=root)
        root.destroy()
        return
    try:
        server.start()
        Panel(root, server)
        root.deiconify()
        root.mainloop()
    finally:
        server.close()


if __name__ == "__main__":
    main()
