# Hanbit Broadcast 통합 개발 로드맵
2026-12-27 기준. 현장 투입 목표 12/29, 12/28 통합 시험 및 검증본 동결. 방송 연속성 최우선, 추가 비용 0원 목표.

## 작업 순서 및 상태
이 표는 최신 개발 우선순위의 기준이다. 과거 TASKS/HANDOFF 일정과 충돌 시 최신 사용자 지시 및 본 표를 우선한다. P1 내부 순서는 의존성과 현장 안정성에 따라 조정 가능하다.

| 우선순위 | 작업 | 브랜치 | 상태 / 선행 조건 |
|---|---|---|---|
| P0 | 관전 오브젝트 API 검증 | experiment/objective-api | 생성 완료, 실측 대기. DragonKill/HeraldKill/BaronKill/HordeKill, eventdata/allgamedata/playerlist, 전령의 눈, 실제 HUD 대조, 탐색/복귀/포커스/사설 관전 검증 |
| P0 | 현장 방송 안정성 검증 | 미생성(검증 작업) | 학교 PC, OBS 장면/비상 장면, 음향, 연결 복구, 1080p30 QSV, EXE 및 배포 확인. 기존 필수 검증 유지 |
| P1 | 오브젝트 API 기반 수집 구현 | feature/objective-api (예정) | P0 실측 결과에 따라 결정. 처치/진영/종류/타이머/영혼/장로, OCR 보조 |
| P1 | 기존 OCR/오브젝트 버그 수정 | fix/* (개별 생성 예정) | P0 API 검증 후 필요한 수정만 진행. 유충→바론 오표시, 유충/용 깜빡임, 용 획득 누락 및 오탐 |
| P1 | 전령 획득 팀 및 보유 선수 표시 | feature/herald-holder (예정) | 오브젝트 API 검증 선행. 처치자와 보유자 구분 |
| P1 | 경기 종료 통계 API 검증 | experiment/postgame-api | 생성 완료, 실측 대기. LCU 종료 통계 및 Match-V5 사설 경기 조회, 관전자 10명 피해량/골드 |
| P1 | 결과 통계 UI | feature/postgame-stats (예정) | API 검증 선행. 피해량/총 획득 골드, 미수신 시 기존 결과 화면 유지 |
| P1 | 밴픽 API 검증 | experiment/draft-api | 생성 완료, 실측 대기. LCU session/WebSocket, 픽/밴/확정/타이머/교환, 관전자 접근 |
| P1 | 밴픽 자동화 | feature/draft-automation (예정) | API 검증 선행. 미지원 시 이미지 매칭 검토, 수동 입력 유지 |
| P1 | 대기 화면 카운트다운 | feature/waiting-countdown | 기획 커밋 완료, 미구현. 제어판 제어, 상태 복구, OBS 수동 전환. 해당 브랜치 WAITING_COUNTDOWN_PLAN.md 참조 |
| P2 | 추가 통계/이벤트 알림/MVP 등 | feature/* (예정) | SPEC의 확장 기능. 필수 송출 안정성 우선, 실제 가용 데이터에 따라 범위 결정 |

## 기존 구현 및 미검증
- 기존 상단 HUD, 드래곤 아이콘/영혼/장로 타이머, 좌하단 로고, 리플레이 전환, 수동 10픽·10밴 및 승자 확정 결과 화면은 구현 기록 있음. 실제 관전/OBS 정확성은 별도 검증 필요.
- 현재 운영 정책: 롤 관전 창 직접 조작, OBS 자체 기능 또는 장면 버튼, 제어판 경기 정보/수동 보정. 폐기된 롤 단축키 및 Replay API 쓰기 기능 복구하지 않는다.
- API 미지원 또는 실패 시 검증된 수동/기본 화면으로 대체. 미검증 기능은 결승 송출에 강제 적용하지 않는다.

## 브랜치 및 완료 기준
main은 검증 배포본, develop은 통합용. feature/fix/experiment 작업은 각각 독립 브랜치. 예정 이름은 아직 생성되지 않았음을 의미한다. 실기 필요한 작업은 실제 검증 전 병합 금지. PR에 테스트 결과, 미검증 항목, 회귀 테스트 및 운영 영향 기록. 실험 성공 여부와 구현 완료를 구분한다.
개발 시작 시 ROADMAP, AGENTS, SPEC, HANDOFF 확인. 작업 종료 시 ROADMAP 상태 및 관련 문서 갱신.

## 상세 문서
- SPEC.md: 요구사항 및 방송 구성
- TASKS.md: 세부 검증 체크리스트 및 과거 일정
- HANDOFF.md: 최신 운영 상태, 진단 및 인수인계
- BUGS.md: 버그 상세 및 재현 정보
- PROGRESS.md: 개발 이력
- AGENTS.md: 개발 규칙
- feature/waiting-countdown의 WAITING_COUNTDOWN_PLAN.md: 대기 타이머 상세 기획

이 문서는 기존 기록과 사용자 지시를 통합한 계획이며 코드 구현이나 실기 검증 완료를 의미하지 않는다.
