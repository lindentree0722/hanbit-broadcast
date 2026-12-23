# 제안 구조
Python/PySide6 제어판 → 경기 상태 관리 → 로컬 WebSocket → HTML/CSS/JS 오버레이 → OBS → YouTube.
OBS WebSocket으로 장면을 제어하고 SQLite에 복구 상태, 로컬 JSON에 설정을 둔다. PyInstaller로 패키징한다.
OBS 장면 순서는 WAITING, ROSTER, BRACKET, HIGHLIGHT, DRAFT, LIVE, REPLAY, RESULT, MVP, EMERGENCY다. 마지막 장면은 원본 게임 캡처와 오디오만 사용한다. 게임 캡처·음향·송출 계정·인코더는 현장 설정이다.

## 데이터 경로
공식 API를 관전 환경에서 검증한 뒤 부족한 필드만 원본 화면의 지정 영역에서 OpenCV와 CPU OCR로 초당 2~5회 읽는다. 합성 화면을 다시 읽지 않는다.
필드별 출처·관측 시각·검증 상태를 저장한다. 시간 역행, 킬 감소, 골드 급변은 복수 프레임으로 확인한다. 수동값 우선, 연결 실패 시 마지막 정상값과 지연 경고, 장기 실패 시 숨김. 경기 변경 시 이전 상태를 분리한다.
부하 시 장식 → OCR 빈도 → 리플레이 → 통계 순으로 축소하고 마지막에는 원본으로 전환한다. 리플레이는 OBS 버퍼와 송출 인코더 공유를 시험한다. 앱 종료 시 OBS 독립 단축키로 복귀한다.
