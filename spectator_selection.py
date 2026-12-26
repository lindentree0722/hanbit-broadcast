"""Per-process, operator-calibrated selection. Never persist or log identifiers."""
import time

SLOTS = tuple([str(n) for n in range(1, 6)] + [f"f{n}" for n in range(1, 6)])
LABELS = tuple(("레드 " if k.startswith("f") else "블루 ") + k.upper() for k in SLOTS)


class Selection:
    def __init__(self):
        self.pid = None
        self.targets = {}
        self.follow = False
        self.original = None

    def attachment(self, enable, get_pid, render, wait=time.sleep, expected=None):
        pid = get_pid()
        if pid != self.pid:
            self.targets.clear()
            self.pid, self.follow, self.original = pid, False, None
            return "현재 경기에서 선수를 먼저 등록하세요"
        if not enable:
            self.follow = False
            if self.original is None:
                return "복원할 추적 설정 없음"
        state = render()
        target = state.get("selectionName")
        if enable and (target not in self.targets.values() or (expected is not None and target != expected)):
            return "등록한 선수 키를 먼저 누르세요"
        if type(state.get("cameraAttached")) is not bool or get_pid() != pid:
            return "경기 또는 추적 설정 확인 실패"
        if enable and self.original is None:
            self.original = state["cameraAttached"]
        desired = True if enable else self.original
        if state["cameraAttached"] != desired:
            render({"cameraAttached": desired})
            wait(0.2)
        check = render()
        if get_pid() != pid or check.get("cameraAttached") is not desired:
            self.follow = False
            return "추적 설정 미확인 · 롤 화면 확인"
        if not enable:
            self.original = None
            return "기존 추적 설정 복원 완료"
        self.follow = check.get("selectionName") == target
        return "추적값 ON · 실제 이동 확인 필요" if self.follow else "선택 변경 · 추적 복원 권장"

    def perform(self, key, get_pid, render, wait=time.sleep):
        save = key.startswith("register:")
        slot = key.removeprefix("register:")
        label = LABELS[SLOTS.index(slot)]
        pid = get_pid()
        if pid != self.pid:
            self.targets.clear()
            self.pid, self.follow, self.original = pid, False, None
        if not save and slot not in self.targets:
            return label + " 미등록 · 롤에서 선수를 선택하고 현재 선택 등록"
        state = render()
        if "selectionName" not in state:
            return "이 관전 환경에 selectionName이 없습니다"
        current = state["selectionName"]
        if get_pid() != pid:
            self.targets.clear()
            return "경기 변경 · 다시 등록하세요"
        if save:
            if not isinstance(current, str) or not current.strip() or len(current) > 256:
                return "선택값 없음 · 롤에서 선수 선택 후 다시 등록"
            if any(k != slot and v == current for k, v in self.targets.items()):
                return "이미 다른 키에 등록된 대상 · 롤에서 선택 확인"
            self.targets[slot] = current
            return label + " 등록 완료 · " + str(len(self.targets)) + "/10"
        target = self.targets[slot]
        if current == target and self.follow:
            return label + " · " + self.attachment(True, get_pid, render, wait, target)
        if current == target:
            return label + " 이미 선택됨 · 카메라 위치는 롤에서 확인"
        try:
            render({"selectionName": target})
        except Exception:
            return label + " 선택 요청 응답 실패 · 롤 화면 확인"
        for delay in (0.12, 0.25):
            wait(delay)
            response = render()
            if get_pid() != pid:
                self.targets.clear()
                return "경기 변경 · 다시 등록하세요"
            if response.get("selectionName") == target:
                if self.follow:
                    if response.get("cameraAttached") is True:
                        return label + " 선택 일치 · 추적값 ON · 실제 이동 확인 필요"
                    if response.get("cameraAttached") is False and get_pid() == pid:
                        render({"cameraAttached": True})
                        wait(0.2)
                        check = render()
                        if (get_pid() == pid and check.get("selectionName") == target
                                and check.get("cameraAttached") is True):
                            return label + " 선택 일치 · 추적값 ON · 실제 이동 확인 필요"
                    self.follow = False
                    return label + " 추적 미확인 · 추적 복원 권장"
                return label + " 선택값 일치 · 실제 카메라 이동 확인 필요"
        return label + " 선택값 변경 미확인 · 롤 직접 선택 사용"
