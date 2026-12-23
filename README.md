# Hanbit Broadcast
2026 안성고 한빛제 LoL 중계 시스템 · v0.0.2

오프라인 경기 상태 모듈 구현 단계다. 실행 파일과 OBS 장면은 아직 없다.
[확정 기획](SPEC.md) · [구조](ARCHITECTURE.md) · [개발 순서](TASKS.md) · [실전 검증](TESTING.md) · [인수인계](HANDOFF.md)

중계자 1명이 관전과 OBS를 운영한다. 음악실에서 YouTube Live를 재생하고 해설자 2명이 현장 마이크로 해설한다.

Python 3.10 이상에서 python match_state.py 로 메모리 전용 데모를 실행한다. python -m unittest -v 로 테스트한다. 외부 패키지는 필요 없다.
