# Hanbit Broadcast
2026 안성고 한빛제 LoL 중계 시스템 · v0.0.2

운영 제어판·상단 킬 점수판·방송 그래픽 개발 단계다. OBS 연결 제어 초안을 포함한다. Windows EXE와 배포용 OBS 장면은 아직 없다.
[확정 기획](SPEC.md) · [구조](ARCHITECTURE.md) · [개발 순서](TASKS.md) · [실전 검증](TESTING.md) · [인수인계](HANDOFF.md)

중계자 1명이 관전과 OBS를 운영한다. 음악실에서 YouTube Live를 재생하고 해설자 2명이 현장 마이크로 해설한다.

Python 3.10 이상 및 Tkinter 환경에서 `python desktop.py`로 운영 제어판을 실행한다. [제어판 사용법](DESKTOP.md) · [방송 그래픽](GRAPHICS.md) · [OBS 연결](OBS.md). python -m unittest -v 로 테스트한다. 외부 패키지는 필요 없다.
