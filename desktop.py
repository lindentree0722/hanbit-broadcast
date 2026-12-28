"""Local-only operator panel (Python/Tk, no OBS dependency)."""
import tkinter as tk
from tkinter import ttk, messagebox
from broadcast_state import BroadcastState, DEFAULT_LABELS
from scoreboard import BroadcastServer
from countdown_panel import open_countdown
from graphics_config import load
from obs_panel import OBSPanel
from obs_setup import SLOTS, URLS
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
            row=0, columnspan=2, sticky="w", pady=(0, 8))
        ttk.Button(outer, text="OBS 장면 관리", command=self.open_obs).grid(row=0,column=2,sticky="e")
        self.status = tk.StringVar()
        self.live = tk.StringVar()
        ttk.Label(outer, textvariable=self.status, wraplength=650).grid(row=1, columnspan=3, sticky="w")
        ttk.Label(outer, textvariable=self.live, wraplength=650, font=("Segoe UI", 15, "bold")).grid(
            row=2, columnspan=3, sticky="w", pady=(8, 16))

        def pages(parent, names):
            book = ttk.Notebook(parent)
            book.grid(row=3, columnspan=3, sticky="nsew")
            parent.rowconfigure(3, weight=1)
            children = []
            for name in names:
                frame = ttk.Frame(book, padding=14)
                frame.columnconfigure(1, weight=1)
                book.add(frame, text=f"   {name}   ")
                children.append(frame)
            return book, children

        self.tabs, (waiting, draft, game, result, mvp) = pages(outer, SLOTS)
        _, (live, dragons, manual) = pages(game, ("실시간 조작", "보정", "수동 점수"))
        self.address = tk.StringVar(value=server.address + URLS[0])
        ttk.Label(outer, text="OBS 소스 주소").grid(row=4, sticky="w", pady=10)
        ttk.Entry(outer, textvariable=self.address, state="readonly").grid(
            row=4, column=1, sticky="ew", padx=8)
        self.switch_label = tk.StringVar(value="대기 장면으로 전환")
        ttk.Button(outer, textvariable=self.switch_label, command=self.switch_scene).grid(row=4,column=2)
        self.tabs.bind("<<NotebookTabChanged>>", self.scene_selected)

        self.labels = [tk.StringVar(value=value) for value in self.state.snapshot()["labels"]]
        for i, (title, var) in enumerate(zip(("블루팀", "레드팀", "경기명"), self.labels), 3):
            ttk.Label(waiting, text=title).grid(row=i, column=0, sticky="w", pady=3)
            ttk.Entry(waiting, textvariable=var).grid(row=i, column=1, columnspan=2, sticky="ew", padx=(12, 0))
        ttk.Button(waiting, text="팀·경기명 적용", command=self.apply_labels).grid(row=6, column=2, sticky="ew", pady=6)
        ttk.Button(waiting, text="대기 카운트다운", command=lambda: open_countdown(
            root, server.countdown)).grid(row=6,column=0,sticky="ew")
        ttk.Button(waiting, text="다음 경기 준비",command=self.next_match).grid(row=6,column=1,padx=12,sticky="ew")

        for page, hint, text, action in (
            (draft, "대기 탭에서 팀명을 적용한 뒤 양 팀의 밴과 픽을 입력하세요.", "밴픽 편집", self.draft_dialog),
            (result, "승리 팀과 최종 점수를 확인하고 경기 결과를 반영하세요.", "경기 결과 확정 · 수정", self.result_dialog),
            (mvp, "경기 결과를 확정한 뒤 MVP를 선택하세요.", "MVP 선정", self.select_mvp),
        ):
            ttk.Label(page, text=hint).grid(row=0,column=1,sticky="w",pady=10)
            ttk.Button(page, text=text, command=action).grid(row=1,column=1,sticky="ew",ipady=6)

        from live_draft import LiveDraft
        self.live_draft = LiveDraft(self.state)
        self.draft_button = tk.StringVar(value="실시간 자동 밴픽 시작")
        self.draft_status = tk.StringVar()
        def toggle_draft():
            if self.live_draft.token:
                self.live_draft.pause()
            else:
                self.live_draft.start()
        ttk.Button(draft,textvariable=self.draft_button,command=toggle_draft).grid(
            row=2,column=1,sticky="ew",pady=8,ipady=5)
        ttk.Label(draft,textvariable=self.draft_status,wraplength=580).grid(row=3,column=1,sticky="w")
        ttk.Label(draft,text="밴픽 편집을 열면 자동 반영이 중지됩니다.").grid(row=4,column=1,sticky="w")
        self.live_draft.tick(root)

        from notices import show_options
        from score_editor import open_editor
        ttk.Button(live,text="스코어보드 편집",command=lambda:open_editor(root,server)).grid(row=0,column=0,sticky="ew")
        ttk.Button(live,text="세트 스코어",command=self.series).grid(row=0,column=1,padx=6,sticky="ew")
        ttk.Button(live,text="경기 알림 설정",command=lambda:show_options(root,server.http)).grid(row=0,column=2,sticky="ew")
        from comparison import panel as comparison_panel
        def toggle_kda():
            try:
                server.http.compare.toggle_kda(server)
            except ValueError as exc:
                messagebox.showinfo('KDA · 아이템',str(exc),parent=root)

        ttk.Button(live,text='골드 · 비교',command=lambda:comparison_panel(root,server)).grid(
            row=1,column=0,sticky='ew',pady=4)
        self.kda_label = tk.StringVar(value='KDA · 아이템 켜기')
        ttk.Button(live,textvariable=self.kda_label,command=toggle_kda).grid(
            row=1,column=1,sticky='ew',padx=6)
        ttk.Button(live,text='비교 즉시 닫기',command=server.http.compare.hide).grid(
            row=1,column=2,sticky='ew')
        ttk.Button(live, text="점수판 숨기기", command=lambda: self.state.hide()).grid(row=2,column=0,sticky="ew")
        ttk.Button(live, text="점수판 표시", command=lambda: self.state.hide(False)).grid(row=2,column=1,padx=6,sticky="ew")
        ttk.Button(live, text="경기 초기화", command=self.reset_match).grid(row=2,column=2,sticky="ew")
        self.replay_status = tk.StringVar()
        ttk.Label(live,textvariable=self.replay_status).grid(row=3,column=2,sticky="e")
        self.effects = tk.BooleanVar(root, True)
        ttk.Checkbutton(live, text="롤 자체 리플레이 자동 감지",
                        variable=self.effects, command=lambda: server.timeline.enable(
                            self.effects.get())).grid(row=3, columnspan=2, sticky="w", pady=4)

        self.auto_kda = tk.BooleanVar(root, False)
        ttk.Checkbutton(live,text="KDA 자동 표시 · 근접 + 체력 감소 감지 · 5초 후 복귀",
                        variable=self.auto_kda,command=lambda:server.http.compare.automatic(
                            self.auto_kda.get())).grid(row=4,columnspan=3,sticky="w",pady=4)
        from grub_panel import attach as attach_grubs
        self.refresh_grubs = attach_grubs(dragons,server)
        from baron_panel import attach as attach_baron
        attach_baron(dragons,server)
        self.manual = [tk.StringVar(value="") for _ in range(3)]
        for i, (title, var) in enumerate(zip(("블루 킬", "레드 킬", "게임 시간 (초)"), self.manual), 8):
            ttk.Label(manual, text=title).grid(row=i, column=0, sticky="w", pady=3)
            ttk.Entry(manual, textvariable=var).grid(row=i, column=1, sticky="ew", padx=12)
        ttk.Button(manual, text="현재 값 가져오기", command=self.copy_current).grid(row=8, column=2, sticky="ew")
        ttk.Button(manual, text="수동 점수 적용", command=self.apply_manual).grid(row=9, column=2, sticky="ew")
        ttk.Button(manual, text="점수판 자동 수집 재시작", command=self.reset).grid(row=10, column=2, sticky="ew")

        choices = ("미지정","바람","바다","대지","화염","화학공학","마법공학")
        ttk.Label(dragons,text="첫 용 종류").grid(row=18,column=0,sticky="w")
        self.first = ttk.Combobox(dragons,state="readonly",values=choices)
        self.first.current(0)
        self.first.grid(row=18,column=1,sticky="ew",padx=6)
        def select_first(event):
            from hud_reader import KINDS
            server.http.first_drake = (self.state.generation(), (None,*KINDS[:6])[self.first.current()])
        self.first.bind("<<ComboboxSelected>>",select_first)
        def credit_first():
            snap = self.state.snapshot(include_hud=True)
            gen, kind = server.http.first_drake
            view = server.timeline.snapshot()
            cache = server.http.objectives
            if (not kind or gen != snap['generation'] or snap['mode']!='auto'
                    or not snap['output'] or snap['output']['clock']<300
                    or view['cue'] or view['replay'] or any((snap['hud'] or {}).get('dragons') or [])
                    or (cache.generation==gen and any(cache.teams))
                    or (server.http.first_credit or [None])[0]==gen):
                messagebox.showinfo("첫 용 보정","첫 용 종류를 선택하고 라이브에서 집계 누락 시에만 사용하세요.",parent=root)
                return
            answer = messagebox.askyesnocancel("첫 용 획득 팀",
                f"{self.first.get()} 드래곤을 획득한 팀을 확인하세요.\n예 = 블루 / 아니요 = 레드 / 취소 = 변경 없음",parent=root)
            if (answer is not None and gen==self.state.generation()
                    and not (cache.generation==gen and any(cache.teams))):
                server.http.first_credit = (gen,snap['output']['clock'],int(not answer),kind)
        ttk.Button(dragons,text="첫 용 획득 누락 보정",command=credit_first).grid(row=18,column=2,sticky="ew")
        from drake_panel import attach as attach_drakes
        attach_drakes(dragons,server)
        root.update_idletasks()
        root.minsize(max(650, outer.winfo_reqwidth()), max(480, outer.winfo_reqheight()))
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()

    def draft_dialog(self):
        self.live_draft.pause()
        labels, slots = self.state.draft_input()
        win = tk.Toplevel(self.root)
        win.title("한빛제 밴픽 · " + labels[2])
        win.transient(self.root)
        panel = ttk.Frame(win, padding=16)
        panel.pack(fill="both", expand=True)
        fields = []
        status = tk.StringVar(win, "챔피언 한글 이름 또는 영문 ID 입력 · 빈칸은 대기 · - 는 패스")
        ttk.Label(panel, textvariable=status).grid(row=0, columnspan=5, pady=8)
        for i, team in enumerate(labels[:2]):
            ttk.Label(panel, text=team, wraplength=260).grid(row=1, column=1+i*2, columnspan=2)
            for j, title in enumerate(("픽", "밴")):
                ttk.Label(panel, text=title).grid(row=2, column=1+i*2+j)
        for row in range(5):
            ttk.Label(panel, text=str(row+1)).grid(row=3+row, column=0)
        for index, value in enumerate(slots):
            var = tk.StringVar(win, value)
            fields.append(var)
            box = ttk.Entry(panel, textvariable=var, width=17)
            box.grid(row=3+index%5, column=1+2*((index//5)%2)+index//10, padx=4, pady=5)
            if not index:
                box.focus_set()

        def send(event=None):
            try:
                self.live_draft.pause()
                self.state.publish_draft(labels, [v.get() for v in fields])
            except ValueError as exc:
                status.set(str(exc))
                return
            status.set("밴픽 반영 완료 · " + self.server.address + "/draft-full")

        def clear():
            if messagebox.askyesno("밴픽 초기화", "양 팀의 픽과 밴을 지울까요?", parent=win):
                for v in fields:
                    v.set("")
                send()

        ttk.Button(panel, text="초기화", command=clear).grid(row=8, column=1)
        ttk.Button(panel, text="밴픽 반영 (Enter)", command=send).grid(row=8, column=3, columnspan=2)
        win.bind("<Return>", send)
        from draft_preview import attach
        attach(win, panel, fields, status)

    def result_dialog(self):
        labels, frame = self.state.result_input()
        win = tk.Toplevel(self.root)
        win.title("결과 장면 · " + labels[2])
        win.transient(self.root)
        win.grab_set()
        panel = ttk.Frame(win, padding=18)
        panel.pack(fill="both", expand=True)
        winner = tk.IntVar(win, -1)
        ttk.Label(panel, text="승리 팀 선택 및 최종 기록 확인", font=("Segoe UI", 13, "bold")).grid(
            row=0, columnspan=3, pady=8)
        fields = []
        for i, key in enumerate(("blue_kills", "red_kills", "clock")):
            if i < 2:
                ttk.Radiobutton(panel, text=labels[i], variable=winner, value=i).grid(row=i+1, column=0, sticky="w")
            else:
                ttk.Label(panel, text="경기 시간").grid(row=3, column=0, sticky="w")
            value = tk.StringVar(win, str(frame[key]) if frame else "")
            fields.append(value)
            ttk.Entry(panel, textvariable=value, width=10).grid(row=i+1, column=1, padx=8, pady=4)
            ttk.Label(panel, text="킬" if i < 2 else "초").grid(row=i+1, column=2)
        ttk.Label(panel, text="마지막 기록이 실제 종료 시점과 맞는지 확인하세요.").grid(row=4, columnspan=3, pady=10)

        from result_import import attach, matches
        selected = attach(win,panel)

        def confirm():
            from broadcast_state import checked_frame
            try:
                values = checked_frame(dict(zip(("blue_kills", "red_kills", "clock"),
                                                (int(v.get()) for v in fields))))
            except ValueError:
                messagebox.showerror("입력 오류", "킬 0~999, 시간 0~86400초를 입력하세요.", parent=win)
                return
            side = winner.get()
            if side < 0:
                messagebox.showerror("승리 팀", "승리 팀을 선택하세요.", parent=win)
                return
            minutes, seconds = divmod(values["clock"], 60)
            note = (f"{labels[side]} 승리 · {minutes:02}:{seconds:02}\n"
                    f"{labels[0]} {values['blue_kills']} : {values['red_kills']} {labels[1]}\n"
                    "이 내용을 결과 장면에 표시할까요?")
            stats = list(selected) or None
            if stats:
                if not matches(stats,values,self.state.last_lineup()):
                    messagebox.showerror("기록 불일치","양 팀 챔피언 및 킬 합계를 확인하거나 통계를 제외하세요.",parent=win)
                    return
                note += "\n참가 선수의 종료 통계도 표시합니다."
            if messagebox.askyesno("결과 확정", note, parent=win):
                try:
                    self.state.publish_result(labels, side, values, stats)
                except ValueError as exc:
                    messagebox.showerror("결과 오류", str(exc), parent=win)
                    return
                win.destroy()

        def clear():
            if messagebox.askyesno("결과 초기화", "결과 장면을 확정 대기로 돌릴까요?", parent=win):
                self.state.clear_result()
                win.destroy()

        ttk.Button(panel, text="확정 대기로 초기화", command=clear).grid(row=5, column=0)
        ttk.Button(panel, text="결과 반영", command=confirm).grid(row=5, column=1, columnspan=2)

    def scene_selected(self, event):
        index = self.tabs.index("current")
        self.address.set(self.server.address + URLS[index])
        self.switch_label.set(SLOTS[index] + " 장면으로 전환")

    def switch_scene(self):
        panel = self.obs_panel
        if panel is None or panel.closed or not panel.connected:
            self.open_obs()
            return
        if panel.busy:
            messagebox.showinfo("OBS", "OBS 작업이 끝나면 다시 시도하세요.", parent=self.root)
            return
        panel.switch(self.tabs.index("current"))

    def select_mvp(self):
        from mvp_review import panel
        panel(self.root, self.state)

    def open_obs(self):
        if self.obs_panel is None or self.obs_panel.closed:
            self.obs_panel = OBSPanel(self.root, self.server.timeline)
        else:
            self.obs_panel.win.lift()

    def series(self):
        teams = self.state.snapshot()["labels"][:2]
        wins = self.server.http.series
        win = tk.Toplevel(self.root)
        win.title("세트 스코어 · 3판 2선승")
        win.transient(self.root)
        win.grab_set()
        fields = []
        for i, team in enumerate(teams):
            ttk.Label(win, text=team).grid(row=i, column=0, padx=12, pady=8)
            value = tk.StringVar(win, value=str(wins.get(team, 0) if set(wins)==set(teams) else 0))
            fields.append(value)
            ttk.Combobox(win, textvariable=value, state="readonly", values=(0,1,2),
                         width=4).grid(row=i, column=1, padx=12)
        def apply():
            scores = [int(v.get()) for v in fields]
            if len(set(teams)) < 2 or sum(scores)>3:
                messagebox.showerror("세트 스코어", "팀 이름이 같거나 2 대 2인 경우 적용할 수 없어.", parent=win)
                return
            self.server.http.series = dict(zip(teams, scores))
            win.destroy()
        ttk.Button(win, text="송출 적용", command=apply).grid(row=2,columnspan=2,pady=8)

    def apply_labels(self):
        try:
            self.state.set_labels([v.get() for v in self.labels])
        except ValueError as e:
            messagebox.showerror("입력 오류", str(e), parent=self.root)

    def next_match(self):
        labels = [v.get().strip() for v in self.labels]
        if any(not value or len(value)>64 for value in labels):
            messagebox.showerror("입력 확인","팀명과 경기명을 확인하세요.",parent=self.root)
            return
        if not messagebox.askyesno("다음 경기 준비",
                "점수·밴픽·결과·MVP·카운트다운을 초기화하고 자동 수집을 멈출까요?\n"
                "다음 관전 화면이 열린 뒤 점수판 자동 수집 재시작을 누르세요.",parent=self.root):
            return
        try:
            self.server.countdown.change('reset')
        except OSError as exc:
            messagebox.showerror("초기화 실패",str(exc),parent=self.root)
            return
        self.live_draft.pause()
        self.state.set_labels(labels,next_match=True)
        self.server.http.vision = None
        self.server.timeline.enable(False)
        for var in self.manual:
            var.set("")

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

    def reset_match(self):
        if not messagebox.askyesno("경기 초기화", "현재 경기 기록과 표시를 초기화하고 수집을 재시작할까요?\n열려 있는 경기의 API 기록은 다시 수집됩니다.",parent=self.root):
            return
        self.live_draft.pause()
        self.server.reset_match(self.effects.get())
        for var in self.manual:
            var.set("")

    def reset(self):
        if messagebox.askyesno("자동 복귀", "수동 값과 이전 자동 표본을 삭제하고 새 데이터를 받을까요?", parent=self.root):
            self.state.resume_auto()
            self.server.timeline.enable(self.effects.get())
            for var in self.manual:
                var.set("")

    def refresh(self):
        self.draft_button.set("실시간 자동 밴픽 중지" if self.live_draft.token else "실시간 자동 밴픽 시작")
        self.draft_status.set(self.live_draft.status)
        self.auto_kda.set(self.server.http.compare.auto)
        self.kda_label.set('KDA · 아이템 끄기' if self.server.http.compare.kda_active() else 'KDA · 아이템 켜기')
        if self.server.http.first_drake[0] != self.state.generation():
            self.first.current(0)
        snap = self.state.snapshot(include_hud=True)
        timeline = self.server.timeline
        view = timeline.snapshot(include_position=True)
        self.refresh_grubs(snap,view)
        self.replay_status.set("감지 꺼짐" if not timeline.enabled else
                               "롤 REPLAY" if view["replay"] else
                               "전환 중" if view["cue"] else
                               "감지 중" if "position" in view else "시간 대기")
        connection = "자동 데이터 수신 중" if snap["fresh"] else "자동 데이터 없음 / 지연 / 검증 실패"
        if snap["waiting"]:
            connection = "다음 경기 대기 · 관전 진입 후 자동 수집 재시작"
        mode = "수동" if snap["mode"] == "manual" else "자동"
        output = "숨김" if snap["output"] is None else "표시"
        vision = getattr(self.server, 'vision_status', '')
        suffix = f"  |  HUD {vision}" if vision else ""
        import os
        if os.environ.get('HANBIT_LIVE_EVENTS')=='1':
            exp = (snap.get('hud') or {}).get('liveEvents') or {}
            suffix += f" | LE {exp.get('status','대기')} {exp.get('count',0)}건"
        self.status.set(f"{connection}  |  {mode} 모드  |  점수판 {output}{suffix}")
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
                if self.obs_panel.close() is False:
                    return
            self.root.destroy()


def main(vision=False):
    root = tk.Tk()
    root.withdraw()
    config = load()
    labels = [config["teams"][0]["name"], config["teams"][1]["name"], config["stage"]] if config else DEFAULT_LABELS
    try:
        import os
        from pathlib import Path
        folder = Path(os.getenv('LOCALAPPDATA') or Path.home()) / 'HanbitBroadcast'
        server = BroadcastServer(BroadcastState(labels), countdown_path=folder/'waiting.json')
    except OSError:
        messagebox.showerror("서버 시작 실패", "포트 8765 사용 중 또는 시작 실패. 기존 scoreboard.py 등을 종료한 뒤 다시 시작하세요.", parent=root)
        root.destroy()
        return
    try:
        server.start()
        if vision:
            from hud_reader import start
            start(server)
        Panel(root, server)
        root.deiconify()
        root.mainloop()
    finally:
        server.close()


if __name__ == "__main__":
    main()
