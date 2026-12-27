## 오브젝트 타이머 · 12/27
초기 이벤트 누락, 생성 후 빈 타이머, 별도 처치 기록 복구 및 리플레이 동기화 검사. Python 71건과 Node 3개 파일 통과.

## 결승전 점수판 및 라이브 복귀 · 12/27
상단 포탑·용 아이콘과 수치, 학교 엠블럼 공통 적용, 복귀 감지 수정. Python 69건 및 Node 3개 파일 통과. 모의 경기 로컬 HTTP와 JS 표시 로직 연동 5회 반복 통과.

## 경기 화면 간소화 · 12/27
하단 10명 상세 패널 및 전용 수동 쿨타임 입력 제거.

## 결승 경기 HUD · 12/27
상하단 HUD, 엠블럼, 오브젝트 타이머, 처치 피드, 수동 R/D/F 카운트다운 적용. Python 60건, Node 3개 테스트 파일 통과.

## 대각선 전환 · 12/27
롤 기본 HUD 유지, 49% 너비 점수판, 대기·결과·밴픽 및 좌하단 전환 적용.

## HANBIT 2026 Signature · 12/27
대기·결과·밴픽·점수판과 자동 전환에 학교 색상과 사선 적용. Python 55개, Node 화면 및 전환 테스트 통과.

# 현재 상태
제어판 키 입력 기획 취소. 롤 제어 모듈과 해당 테스트 제거. OBS 버튼 유지, 직접 시간 이동 후 점수 자동 재동기화 추가.

기본 활성화된 읽기 전용 시간 감지와 중립/REPLAY/LIVE 전환, 배지, 비활성 옵션 및 콘솔 시간 간격 추가. 모의 0.8초 포함 Python 55개 및 Node 그래픽·효과 검사 통과.

## 이전 기록
v0.0.1 · 기획 v1.1과 초기 디렉터리 준비. 구현 및 실기 검증 0건.
v0.0.2 · match_state.py 구현. 합성 데이터 단위 테스트 7개 통과. 실제 관전·OBS 미검증.
Phase 1 진단 초안. PROBE.md 참고. 분석기 포함 11개 단위 테스트 통과. Windows 실행 미검증.
개발용 scoreboard.py + scoreboard.html. 14개 단위 검사 통과. 집계값 2건 HTTP 및 JS 모의 DOM 확인. 실제 OBS 미검증.
방송 그래픽 6종 및 CSS 전환 초안. graphics_config.py/graphics.html, 기존 서버 /graphics 와 /graphics-state 연결. 가상 데이터 테스트 표시. Python 단위 테스트 18개, Node 모의 DOM 7화면, HTTP 4경로 통과. OBS 및 실제 브라우저 시각 미검증.

P0 운영 제어판 초안. desktop.py, broadcast_state.py, 기존 HTTP 서버 통합. 자동 프레임 원자적 승인, 3초 미승인 숨김, 수동 킬·시간, 수동 잠금 해제/경기 리셋, 수집 중 리셋 이전 응답 폐기, 운영자 숨김 구현. Python 27개 테스트(HTTP 통합 포함), Node 모의 DOM 7화면, 컴파일 및 Tk import 통과. Windows GUI와 OBS·관전 실측 미검증.

P0 OBS 제어 연동 초안. WebSocket 5.x 인증 및 루프백 고정, 기존 장면 목록/현재 프로그램 장면 조회, 슬롯별 장면 전환, 전환 후 재조회, 연결 오류 시 명령 재시도 금지 및 수동 재연결, 독립 비상 장면 구성 절차. Python 34개 테스트(실제 로컬 WebSocket 모의 서버 포함), Node 모의 DOM 7화면 통과. 실제 OBS 및 Windows GUI, 장면 모음/단축키/EXE는 별도 검증.

Windows 전역 장면 키 1~4 선택 활성화 구현. 모의 등록·충돌·해제·지연 포함 Python 37개 통과. 실제 Windows/롤/OBS 미검증.

장면 키를 F1~F4로 변경. MVP는 창 내부 Ctrl+Shift+5 유지.
열린 롤 리플레이 제어 및 Backspace 전환 구현. 46개 테스트와 WebKit 전환 확인 신호 통과. 게임과 OBS 실기 미검증.
관전 키 7개 및 카메라 상태 등록, 적용 후 조회. 모의 테스트 포함 50개 통과.
메인 및 OBS 제어창 전용 QWER로 전환. Windows 전역 등록 제거. 기존 리플레이 유지.
운영창 전용 선수 10명, Space 자동 카메라, Enter 추정 위치 복귀 추가. Python 52개 및 두 창에서 키 라우팅 22개씩 확인.

일반게임 관전 실측 1회(3표본). OBS 실행 확인, 4455 연결 실패. replay/game·playback·render 각 HTTP 404(3/3), liveclientdata/gamestats 200/파싱 성공이나 시간 유효값 미확인, allgamedata·playerlist·eventdata HTTP 200/진단 파서 실패(3/3). API 필드 미지원은 아직 결론 내리지 않는다. 별도 테스트용 LiveCheck2는 UTF-8 원문 수신과 .NET JSON/Powershell 이중 파싱 및 상태 메타데이터로 보강. 사용자 OBS 서버 설정 적용 보고. 다음은 재측정.

일반게임 관전 재측정(2026-12-24, 3표본): OBS 33.0.3 WebSocket Hello/암호 인증/장면 목록 조회 성공(장면 1개). Live Client API allgamedata·playerlist·eventdata·gamestats JSON 파싱 모두 3/3 성공. 시간 진행, 양 팀 각 5명, 킬 변동, KDA/CS/아이템 및 챔피언 처치·포탑 이벤트 확인. 총 골드·피해량은 이 진단에서 유효값 미확인. Replay API 3경로 404 지속; 사용자는 활성화하지 않았을 가능성을 알림. Riot 공식 game.cfg 활성화 후 재시작하고 관전에서 재측정 필요. 장면 전환 및 실제 제어판 동작은 아직 미검증.

2026-12-26 Replay API 활성화 후 일반 관전 재측정(3표본): replay/game·playback·render 모두 3/3 성공, processID·cameraMode·재생 길이/시간 및 render의 HUD/안개 관련 5개 필드 존재 확인. Live Client API 4경로 3/3 정상, 경기 시간 진행 및 양 팀 5명 확인. 골드·피해량 유효 필드는 여전히 미확인. paused 진단값과 시간 진행이 일치하지 않아 실제 일시정지/복귀 동작은 별도로 확인해야 함. 이번 OBS 프로세스 미실행; 이전 인증 성공 기록 유지. 실제 POST 제어, 선수 시점, 장면 전환 및 사설 관전은 미검증.

2026-12-26 통합 제어판 실행 성공 사용자 보고. 선수 버튼 및 예약 키로 선수 시점 전환 실패, 롤 직접 기본 키 정상. 사용자 요청으로 Windows 입력 전달을 삭제하고 Replay API 단일 제어 경로로 변경. local_api의 GET 기본 인자 누락 수정, 카메라 모드 등록 세션 구분, 미지원 선수 키 안내. Python 55개 단위 테스트 통과. 실제 API POST 적용과 OBS 전환은 재검증 필요.

카메라 변화 기록 창 추가. Replay API 읽기 전용, 58개 단위 검사 통과. Windows 실기 미검증.

일반 관전 D/S/1/2/1 변화 기록이 top, attached=false 한 줄임. camera_probe.py로 명세 및 5개 수동 표본 비교 추가. Windows 재검증 대기.

OBS 전용 장면 5개 및 브라우저 소스 생성, 연결/선택 후 포커스 복귀, 팀명 기본값과 밴픽 바 추가. 모의 OBS 및 로컬 HTTP 테스트.

일반 관전 실측 cameraMode=top, cameraAttached=false 고정. selectionName만 반복 패턴 일치. 공식 render 경로로 등록 및 선택값 재조회 구현. 오프라인 테스트 71개 통과.

메인/OBS 제어창에 공통 Tk 키 처리 적용. Windows 키 코드 우선, 입력란 보호, Esc 복귀, 반복 입력 방지, 단축키 입력 테스트 추가. 74개 오프라인 테스트 통과.

Windows 활성 운영창의 지정 키만 GUI 스레드 GetKeyState로 읽는 방식 추가. 입력 테스트에 한해 키 결과를 콘솔에도 표시. 오프라인 78개 테스트 통과.

사용자 PC에서 Windows 키 인식, OBS 제어, HUD 조작, J +15초, 선수 선택값 일치 확인. 시점 이동은 실패. 선택 후 cameraAttached 실험/복원 추가. 오프라인 83개 통과.

첫 되감기 성공, 복귀 후 재되감기 실패 보고. 짧은 교대 입력 2개 예약 및 시간 재조회, 전환 재시작 수정. 오프라인 90개 통과.

첫 되감기부터 실패하는 사용자 환경에 대해 효과 없는 직접 탐색 선택 및 단계별 시간 로그 추가. 모의 테스트 92개 통과.
