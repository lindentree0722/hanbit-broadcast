## 용 집계 긴급 수정

fix/final-drake-credit에서 팀 문자열과 짧은 배너·지연 타이머 결합 보완. Python 235건 및 HUD 테스트 통과. 현장 원인 미확정. 경기 중에는 경기 → 보정 → 누락 용 1마리 사용. 세트 사이에 교체 후 API·OCR·송출 수 대조.

## 대회용 통합본 2026-12-29

release/hanbit-2026-final 대회용 통합본. StartFinal.cmd에서 LiveEvents와 추정 골드 비활성화. 실제 Windows 관전 및 OBS 검증 대기.

# Hanbit Broadcast 개발 로드맵
2026-12-29 기준 · 미완료 작업만 관리. 기존 구현 이력은 Git 기록에서 확인 가능.

## 남은 검증과 후속 개발

| 우선순위 | 브랜치 | 남은 작업 |
|---|---|---|
| P0 | fix/drake-count-consistency #69 | 처치별 팀·종류·카운트와 리플레이 복귀 대조 |
| P1 | feature/recent-champion-kills | OBS에서 긴 공식 명칭과 동시 구매 아이콘, 최신 3건 유지·30초마다 분석 3초·처치자 진영색 교차검·용 생성됨 표시 확인 |
| P1 | feature/draft-ui-redesign #71 | 16:9 실화면에서 긴 팀명, 세트 마커, 선택·확정·교환, CDN 실패와 소규모 경기 확인 |
| P1 | experiment/postgame-coverage #72 | 사설 경기 종료 후 LCU 실제 필드와 보유한 Match-V5 결과 파일 대조 |
| P2 | experiment/live-events-audit #73 | 실제 관전 연결, API와 시간차, 누락 보충과 중복 여부 대조 |
| P2 | feature/estimated-gold #74 | 보상 계수 교정, 현상금·무료 아이템·판매 처리, 시간대별 오차 및 우세 팀 일치율 측정 |

## 검증 기준

- feature/turret-alert-details에서 실제 포탑 식별자별 라인·차수와 소유 진영, 대체 표시 확인.

- 용은 [Hanbit Drake] 로그의 final과 API·OCR·수동 보정 근거를 실화면과 비교. 기존 로그의 바다·바람 불일치는 실측 기준 미확보.
- 알림은 경기 시각 기준 최신 3건, 리플레이 중 숨김, 복귀 후 미래 기록 및 중복 없음. 전설 아이템 동시 구매와 팀 미확인 표시 확인.
- 종료 통계는 팀별 총 획득 골드와 피해량의 누락 여부를 확인하고 불완전하면 기본 요약 유지.
- 추정 골드는 기본 비활성. 패치별 보상표와 독립 경기 정답을 확보한 후에만 방송 채택 결정. 아이템 가격은 골드 수입에 합산하지 않음. 실제 7분 20초 표본은 기능 확인용으로만 사용.
- 각 PR은 앞 브랜치를 기반으로 한 검토용 초안. 실제 검증 전 병합 금지. 최종 통합 시 develop 기준 재검토.

## 브랜치 및 완료 기준
main은 검증 배포본, develop은 통합용. feature/fix/experiment 작업은 각각 독립 브랜치. 예정 이름은 아직 생성되지 않았음을 의미한다. 실기 필요한 작업은 실제 검증 전 병합 금지. PR에 테스트 결과, 미검증 항목, 회귀 테스트 및 운영 영향 기록. 실험 성공 여부와 구현 완료를 구분한다.
개발 시작 시 ROADMAP, AGENTS, SPEC, HANDOFF 확인. 작업 종료 시 ROADMAP 상태 및 관련 문서 갱신.

## 관련 문서
SPEC.md, TASKS.md, HANDOFF.md, BUGS.md, PROGRESS.md, AGENTS.md, REHEARSAL.md.
