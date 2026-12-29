## 용 집계 긴급 수정

fix/final-drake-credit에서 팀 문자열과 짧은 배너·지연 타이머 결합 보완. Python 235건 및 HUD 테스트 통과. 현장 원인 미확정. 경기 중에는 경기 → 보정 → 누락 용 1마리 사용. 세트 사이에 교체 후 API·OCR·송출 수 대조.

## 대회용 통합본 2026-12-29

새 폴더에 전체 압축 해제 후 기존 제어판을 닫고 StartFinal.cmd 실행. 기존 OBS 장면 유지. 인게임 /, 밴픽 /draft-full, 결과 /graphics?screen=result. 포트 8765. 문제 발생 시 새 프로그램 종료 후 기존 폴더에서 StartVision.cmd 실행.

## 포탑 파괴 알림

feature/turret-alert-details에서 확인. 파괴당한 진영을 표시하고 포탑 점수는 파괴한 팀에 집계. 상세 미확인 시 진영만, 진영도 모르면 포탑 파괴만 표시.

## 최근 경기 알림 및 용 타이머

통합 테스트는 feature/recent-champion-kills에서 진행. #75 알림 유지, #76 용 생성 표시 포함. 00:30~00:32 분석, 00:33 최근 알림 복귀.

## 2026-12-29 후속 개발 검증

통합 테스트 기준은 feature/estimated-gold (#74). 이전 #69~73 포함. 배포본 아님.
- 밴픽은 /draft-full, 인게임은 / 경로 사용. /overlay 의 hud.recentEvents, hud.recentItems 확인.
- 경기 종료 후 py postgame_probe.py 로 LCU 필드 수 확인. 보유한 Match-V5 결과는 py postgame_probe.py match.json 으로 오프라인 검사. complete는 통계 필수 항목 충족 여부이며 경기 일치 확인은 별도.
- Windows 명령 프롬프트에서 set HANBIT_LIVE_EVENTS=1 실행 후 같은 창에서 StartVision.cmd 실행. /overlay 의 hud.liveEvents.audit 에서 matched, conflicts, supplemented, filled, maxDelta 확인. 현재 경기 기록 재대조 수치로 폴링별 합산 금지.
- 추정 골드는 별도 시험에서만 set HANBIT_ESTIMATE_PATCH=16.24 로 활성화 후 같은 창에서 시작. 패치 필드가 없는 경우 운영자 지정값 사용. 협곡·포지션·기록 충족 시 분석 순환에 추정 표시. 수동/실측 골드가 있으면 추정 생략. 임시 계수로 정확도 보장 없음. 두 환경 변수 모두 기본 비활성. 시험 종료 후 해당 명령창 닫기.

## 2026-12-28 리허설 통합본

StartVision.cmd 실행 후 경기 단계마다 CheckRehearsal.cmd로 수신 여부 대조. REHEARSAL.md 참고.

## 백그라운드 관전
StartVision.cmd로 새 의존성을 설치한다. 롤을 최소화하지 않고 OBS에 포커스를 옮겨 HUD 상태를 확인한다.

## 타이머 위치 자동 탐색
새 압축을 풀고 StartVision.cmd 실행. 실행 파일이 없으면 py -m pip install -r requirements-vision.txt 후 py desktop_vision.py 실행.

## 화면 캡처 시작 검사
StartVision.cmd로 실행하고 제어판 HUD 상태 확인.

## 연습 경기 UI 복구
앱 재시작 후 OBS 경기 소스 새로고침. 5대5에서 연습으로 바꾸면 자동 수집 재시작.

## 용 처치 팀 판별
한국어 중앙 처치 알림 유지. 기본 상단 점수판과 채팅은 꺼도 됨. 새 경기마다 수집 재시작.

## 용 처치 알림 보완
기본 점수판 없이 py desktop_vision.py 실행. 미니맵 위 용 타이머를 켠다.

## 드래곤 7종 인식
py desktop_vision.py 사용. 종류별 이미지 별도 설치 불필요. 앱 및 OBS 경기 소스 새로고침.

## 상단 타이머 통합
py desktop_vision.py 실행 및 OBS 새로고침. 왼쪽 용, 오른쪽 유충 → 전령 → 바론.

## 화면 인식 타이머 미리보기 · 12/27
DESKTOP.md 화면 인식 미리보기 참고. py desktop_vision.py 전용. 기본 실행은 포탑 부등호만 제거.

## 복귀 중 타이머 · 12/27
전체 업데이트 후 앱 및 OBS 경기 소스 재시작. 시간 이동 시 타이머 칸 유지 확인.

## 포탑 소유 진영 · 12/27
spectator.py와 objective_probe.py를 함께 업데이트한다. 구형 T1/T2와 TOrder/TChaos 모두 파괴된 포탑 소유 진영 기준이다.

## 되감기 후 포탑 집계 · 12/27
되감기 후 집계는 scoreboard.py, spectator.py, objective_probe.py를 함께 갱신한다. 앱을 실행한 상태에서 overlay 연결과 비표준 포탑 식별자를 별도 확인한다.

## 오브젝트 진단 v2 · 12/27
앱과 롤을 켜 둔 채 진단 파일만 교체하고 용 처치 직후 py objective_probe.py 실행. DESKTOP.md 진단 결과 v2 참고.

## 관전 이벤트와 앞으로 탐색 · 12/27
develop 전체 갱신 후 앱 재시작, OBS 경기 소스 새로고침. 경기 처음부터 수집하고 경기 교체 시 자동 수집 재시작. 처치 직후 py objective_probe.py로 두 API를 대조한다. DESKTOP.md 참고.

## 오브젝트 타이머 · 12/27
앱을 다시 시작하고 OBS 경기 소스를 새로고침. 좌상단 용 또는 장로와 바론 칸 확인.

## 결승전 점수판 및 라이브 복귀 · 12/27
전체 폴더 업데이트 후 앱을 다시 시작하고 OBS의 기존 브라우저 소스를 새로고침. DESKTOP.md의 복귀 감지·초기화 절차 참고.

## 경기 화면 간소화 · 12/27
앱과 OBS 경기 소스를 새로고침한다. 하단 중앙은 비우고 좌하단 로고를 유지한다.

## 결승 경기 HUD · 12/27
DESKTOP.md 결승 경기 HUD 참조. 전체 폴더 갱신 후 OBS 소스 새로고침.

## 대각선 전환 · 12/27
broadcast.css와 scoreboard.py를 함께 업데이트. 앱 재시작 후 OBS 소스 새로고침.

## HANBIT 2026 Signature · 12/27
앱 재시작 후 OBS 브라우저 소스 새로고침. 롤에서 직접 되감기와 복귀를 실행하고 녹화본으로 전환 시점 확인.

# 현재 상태
현재 운영 정책은 DESKTOP.md 참조. 기존 단축키, 선수 등록, 추적 및 되감기 진단 절차는 폐기. 롤 창 직접 조작 및 OBS 자체 기능 사용. 관전 시 점수판 시각 대조 필요.

DESKTOP.md 자동 전환 효과 참조. OBS 경기 브라우저 소스 새로고침 후 직접 되감고 복귀하여 CMD seeking_lead와 실제 화면 시차 확인. 롤 입력은 계속 게임에서 직접 한다.

## 이전 기록
다음 작업은 P0 관전 진단 도구 작성이다. 사설 게임에서 공식 API 응답의 필드 가용성을 기록하고 원본 HUD와 대조한다. 실명과 계정 식별자는 저장하지 않는다. 외장 GPU 여부와 리허설 일정은 미확정이다.
develop에서 python -m unittest -v 실행. 경기별로 고유 ID와 단일 작성자를 사용한다. match_state.py의 지연 3초, 숨김 10초, 골드 급증 기준은 임시값이다. 실제 수집 주기와 비교할 것. 수동 해제는 manual + None. OCR은 다중 프레임 검증 후 전달해야 하며 해당 수집기는 아직 없다. 로컬과 원격 Git 이력이 다르므로 다음 작업은 원격 develop을 기준으로 진행한다.
먼저 HanbitProbe.cmd 결과를 분석한다. 리플레이와 사설 관전은 따로 기록한다. OCR은 필요한 원본 HUD 영역 확인 후에만 진행한다.
SCOREBOARD.md 참고. 실시간 5v5 raw API와 원본 HUD 대조 필요. 현재 골드·오브젝트 제외. 탐색 시 세션 재시작.
GRAPHICS.md 참조. local/graphics.json은 실제 명단 포함 가능하므로 Git 제외 유지. 다음은 Astra Light로 OBS와 사설 관전, OCR 실측 및 운영자 제어판 통합. 전환 영상·실시간 세부 통계·자동 MVP 후보는 아직 없음.

운영 제어판: DESKTOP.md 참고. `python desktop.py`로 실행. scoreboard.py CLI도 유지. BroadcastState는 킬·시간 전체 프레임을 원자적으로 관리하며, 수동 상태와 숨김 상태는 서로 독립이다. 현재 데이터는 메모리 전용으로 재실행 시 초기화된다. GUI 표시와 OBS/사설관전 실측은 아직 못 했다. 다음 우선 작업은 학교 PC 사설 관전·OBS 설치 및 장면/비상 전환 검증, 필요할 경우 OBS 연결 구현. 데이터 검증 결과에 따라 OCR 필요 여부 결정. GitHub 커넥터 설치 및 쓰기 권한 확인됨.

OBS 제어판: OBS.md 참고. 선택 의존성 websockets 16.0 설치 시 OBS 5.x loopback 4455 인증 및 프로그램 장면 제어 가능. 네트워크 오류 시 연결 끊고 운영자가 실제 화면 확인 후 재연결; 장면 변경 자동 재전송 없음. 암호는 저장하지 않는다. 화면 슬롯/단축키는 창 포커스 한정; 전역 단축키는 OBS 자체 비상 장면에서 수동 설정. 실제 OBS 미설치 환경이라 모의 서버/단위 검증만 완료. 다음은 현장 테스트 전 EXE 빌드 스크립트와 배포 체크리스트 또는 실제 PC 실기 검증. 사설 관전 및 OCR 검증은 여전히 필요.

OBS.md 전역 키 절차 참고. 기존 창 내부 전용 설명은 기본 모드에 해당. 전역 키 활성화 후 최소화하고 테스트할 것.

전역 키 켜기 후 F1 대기, F2 밴픽, F3 인게임, F4 결과. 기존 숫자 조합 1~4 제거.
DESKTOP.md 리플레이 절차 참고. 기존 OBS 소스 새로고침 필수. 실제 롤 테스트 필요. 별도 OBS 버퍼/라이브 복귀 미완료.
DESKTOP.md 관전 조작 참고. 카메라 모드는 세션별 등록. 사설 관전에서 render 지원 확인 필요.
최신 변경은 제어판 포커스 한정 QWER 대기·밴픽·경기·결과. 이전 전역 키 안내는 폐기. 리플레이 변경 보류.
이전 키 전달 방식은 2026-12-26 폐기. 최신 키는 DESKTOP.md 참조.
2026-12-24 일반 관전 첫 진단: OBS 실행 중 4455 연결 실패, Replay API 3경로 모두 404, Live Client API 3경로 HTTP 200 후 진단 파서 실패, gamestats 시간 미확인. 사용자 OBS 설정 적용, 수정 진단 파일 HanbitLiveCheck2.cmd 별도 제공. 재검증 결과로 P0 범위를 결정할 것. 원본 JSON을 공개 저장소에 올리지 않는다.

LiveCheck2: OBS 연결 및 일반 관전 Live Client API 수집 통과. 시간/킬/5v5/CS/KDA/아이템/처치 이벤트 확보. 일반 관전 기준 골드·피해량 유효값 미확인. Replay API 활성화 여부 불명으로 404의 관전 지원 여부는 판단 유보. Riot 공식 안내(https://developer.riotgames.com/docs/lol#replay-api)에 따라 기존 game.cfg [General]에 EnableReplayApi=1 설정 후 관전 세션을 다시 열고 동일 진단 도구를 재실행. 다음 실기는 실제 제어판/OBS 4개 장면 구성 및 QWER 전환, 오버레이 대조, 선수/자동 카메라 및 관전 되감기 분리 테스트. 사설 게임과 학교 PC 별도 검증.

2026-12-26: Replay API 활성화 이후 일반 관전 GET 3경로 성공. 사용자는 이전 VAN -81 오류가 해결됐다고 보고함(원인 미확정). OBS 미실행 상태에서 취득한 진단으로 새로운 연결 실패 판단 금지. 다음은 develop 다운로드 후 실제 Windows에서 python desktop.py 실행, 원본 HUD와 킬/시간 대조, 선수 1~5·F1~F5 및 Space·OUNHF, Backspace/Enter 순서로 직접 확인. OBS 실행 후 장면 4개를 생성/매핑하고 QWER, 비상 장면 검증. 테스트 중 실제 송출하지 않는다. API 쓰기와 관전 최신 시점 복귀는 실제로 성공해야 완료 처리.

2026-12-26 사용자 승인: 롤 제어 공식 Replay API 단일 경로. 기존 선수 버튼/키 실패(롤 직접 키 정상), 코드 점검에서 local_api(path, body) 기본 인자 누락도 발견해 GET 호출을 수정함. Windows 창 메시지 코드 삭제, 선수 키는 미지원 안내만 표시. 카메라 모드 등록 후 API 적용, 프로세스 변경 시 초기화. 다음 실제 테스트는 Space/S 등록 및 Backspace/Enter, OUNHF, OBS QWER. 개별 선수 대상 지정은 공식 API 지원 확인 전 보류. Python 55개 통과.

카메라 변화 기록 버튼으로 관전 중 D → S → 1 → 2 → 1 각 2초씩 비교. 모드 및 연결 여부 변화만으로 대상 선택 가능성을 확정하지 않는다.

camera_probe.py는 독립 실행 가능. 관전 창에서 각 키 선택 후 콘솔로 돌아와 Enter. POST 후보와 반복 변화는 직접 선택 지원을 보장하지 않는다.

OBS.md 빠른 설정 참조. Windows에서 QWER와 장면 전환 버튼을 각각 확인. 실제 캡처는 운영자가 UI 아래 추가.

DESKTOP.md 선수 선택 시험 참고. 블루 1만 등록 → 롤에서 2 선택 → 제어판 1. 선택값 변경과 카메라 이동을 각각 판단. POST 후보 목록은 경로별 쓰기 지원을 보장하지 않는다.

첫 테스트는 제어판에서 입력 테스트 체크 → 단축키 모드 클릭 → Q, 1, F1, O 확인. 테스트 해제 후에만 실제 단축키 전송. 두 창에 같은 모드 적용. Windows 실기 확인 필요.

Windows에서 WIN · 활성과 입력 테스트 확인. 실제 Windows GUI 검증 대기.

선수 선택값 일치 후 추적 실험 클릭 → 화면 확인 → 추적 복원. 자동 카메라 모드, Backspace/Enter 별도 검증.

OBS 경기 브라우저 소스 새로고침 후 Backspace → Enter → Backspace 실기 점검. 화면 전환 오류와 시간 이동 미확인 안내를 구분한다.

입력 테스트 해제, 효과 없이 되감기 체크, 경기 30초 이후 15초 뒤로 버튼으로 확인. CMD [Hanbit seek] 로그로 구분.

- develop 전체 업데이트 후 서버 재시작 및 OBS 브라우저 새로고침. assets/hanbit-2026.webp 포함 필수.
- 장로와 영혼은 관전 실기 확인 필요. 미니맵 위 배지 이동은 시안 단계.
- 미니맵 위 패널 적용. 16:9 기본 캡처 기준으로 실제 OBS에서 맵 경계와 타이머 가림 확인.
- /draft-full 전용 시안 승인 전 /draft 기본 주소 유지. 결과 확정 후 기존 결과 장면 전환. GRAPHICS.md 참고.

## 2026-12-28 · 다음 경기 준비
재경기 시 세션을 분리하고 이전 OCR 표본 폐기. Python 143개 및 Node 4개 통과. 새 관전 화면 진입 후 점수판 자동 수집 재시작. 실제 Windows 관전 전환 검증 필요.

## 2026-12-28 · 리플레이 기록 판독
이전 진단 로그와 호환. Python 141개 및 Node 4개 통과. 실표본 중복 킬 5건 확인. 실제 연속 로그와 Windows 리플레이 시간 대조 필요.

## 2026-12-28 · 집 PC 리플레이 진단
ReplayCheck.cmd로 5대5 리플레이 1초 간격 집계. Python 137개 및 Node 4개 통과. Windows 리플레이 실기 필요. 시작 후 별도 명령창에서 Enter로 종료.

## 2026-12-28 · 관전 데이터 검증 강화
아이템 형식 오류 시 비교만 생략. 마지막 관전 라인업이 있으면 종료 통계의 양 팀 챔피언도 대조. Python 136개, Node 4개 통과. 라인업 미수신 시 운영진이 챔피언 확인. Windows 실기 대기.

## 다음 작업 · 2026-12-27
BUGS.md의 유충 타이머 오표시 및 깜빡임 2건부터 재현한다. OCR 원인은 미확정이며 시점별 인식 제안은 검증 전이다. 이번에는 기록만 진행했다.

## 최우선 작업 변경 · 2026-12-27 (사용자 지시, 최신 우선)
- P0: 별도 브랜치 `experiment/objective-api`에서 실제 관전 Live Client API의 DragonKill, HeraldKill, BaronKill, HordeKill 수신 여부 및 필드 검증. eventdata/allgamedata/playerlist와 기존 objective_probe.py 활용. 실제 처치와 대조하고 포커스 전환, 되감기, 복귀, 사설 관전에서 누락/중복 여부 확인. 전령의 눈 아이템 및 보유 선수 식별 가능성도 조사.
- API가 신뢰 가능하면 처치·진영·용 종류 집계는 API 우선, 타이머는 게임 시간과 재생성 규칙으로 계산. OCR은 미지원 정보에 한해 보조 사용. 다음 용 종류와 장로 버프 개별 만료는 별도 검증. 검증 전 develop에 병합하지 않는다.
- 기존 P0 버그 수정은 P1로 하향 및 검증 완료까지 보류: 유충 바론 오표시, 유충/용 타이머 깜빡임, 용 획득 누락 및 오탐. 블루 대지용 처치 약 4분 후 다음 예정 바람용이 레드 획득으로 표시된 사례(정확한 시각은 녹화 확인 예정), 이후 정상 표시. 포커스 관련 가설 미확정.
- 전령 획득 팀/보유 선수 표시 기능은 P1. 실제 API 수신 확인 전 지원 확정 금지. 이번 변경은 계획 기록이며 코드 수정 및 실기 검증 없음.

## 2026-12-28 초상화 아이템 알림
OBS에서 ?itemGuide=1로 위치 확인 후 기본 주소로 복귀. REHEARSAL.md 참조.

## 2026-12-28 하단 KDA 팝업
주기적 자동 호출 없음. 메인 제어판에서 10초 표시 또는 즉시 닫기. 리플레이 전환 후 재호출 필요. 관전 표본 3개에서 각 10명 확인. Python 145개 및 Node 4개 통과. Windows OBS 배치 실측 대기.

## 하단 KDA 디자인 · feature/compact-kda
수동 KDA(#21) 기반. 하단 중앙 폭 49%, 좌우 대칭, 열기 220ms / 닫기 150ms. Python 145건 및 HUD 7칸 DOM 테스트 통과. 브라우저 실행 파일 부재로 실제 배치 및 OBS 초상화 가림은 리허설 확인 필요. 교전 자동화 제외.

## #23 라이브 복귀 시 용·바론 잔여 시간 및 용 집계 유지
동일 세션의 라이브 관측값만 경기 시간으로 복원 · 자동 테스트 추가, Windows 관전/OBS 검증 전 병합 보류.

## #24 용·유충 카운트다운을 동일 경기 초로 보정
인식 시점 차이를 보정하고 API 종료 시각을 정수 초로 올림 · 자동 테스트 추가, Windows 관전/OBS 검증 전 병합 보류.

## #25 경기 초기화 후 자동 수집 재개
확인 후 밴픽·결과 포함 경기 기록 초기화. 연결 중인 경기 API 기록 재수집 가능 · 자동 테스트 추가, Windows 관전/OBS 검증 전 병합 보류.

## #26 첫 용 수동 지정 및 처치 알림 집계
자동 수집 시작 후 첫 용 선택. 수집 재시작하면 재선택. 배너 팀 식별 필요 · 자동 테스트 추가, Windows 관전/OBS 검증 전 병합 보류.

## #27 전령의 눈 보유자 하단 초상화 강조
KDA 표시 중 숨김. Python 149건, Node 4개 통과. 하단 위치 실측 필요 · 자동 테스트 추가, Windows 관전/OBS 검증 전 병합 보류.

## OBS 버퍼 리플레이 · feature/obs-buffer
OBS.md 절차 참고. 20초 프로그램 영상 저장·무음 재생·복귀. Python 155건 및 Node 4개 통과. Windows OBS 장면 전환·오디오·인코딩 부하 실측 전 병합 보류. 연결 끊김 시 OBS에서 수동 복귀.

## 롤 자체 리플레이와 OBS 버퍼 병행
기본 활성화된 롤 자체 리플레이에서 게임 내 직접 되감기·복귀. OBS 장면 관리 창을 열어 두면 롤 전환 감지 시 OBS 클립을 취소하고 복귀 후 20초 대기. 시간 대기·감지 꺼짐·창 재시작 시 직접 확인. Python 156건 및 Node 4개 통과. Windows OBS 실기 전 병합 보류.

## 가변 인원 경기 · feature/flexible-rosters
팀당 0~5명, 전체 최소 1명. 인원 변경 시 자동 수집 재시작. 초상화 중앙 정렬 가정, 실제 좌표 확인 필요. 밴픽은 기존 5대5 유지. Python 159건(35조합 포함), Node 4개 통과. Windows 실기 전 병합 보류.

## 첫 용 집계 보완 · fix/first-drake-count
첫 용 선택 후 재생성 타이머로 수동 표시 종료. 처치 팀 미확인 시 첫 용 획득 누락 보정에서 예=블루, 아니요=레드. 둘째 용 처치 전 사용. Python 161건 및 Node 4개 통과. 실제 Windows OCR 검증 전 병합 보류.

## 스코어보드 편집 · feature/score-editor
DESKTOP.md 참조. 항목별 송출 보정, 유충 수동 카운트. Python 165건 및 Node 4개 통과. 실제 Windows 제어판·OBS 배치 검증 전 병합 보류.

## OCR 타이머 기준 유지 · fix/ocr-stable-countdown
경기 초 기준 ±1초 이내면 확인 시각만 기록. 다른 값은 서로 다른 초에 두 번 검증 후 보정. Python 167건 및 Node 4개 통과. Windows 실기 검증 전 병합 보류.

## 관전자 LiveEvents 실험 · experiment/live-events-objectives
최신 fix/ocr-stable-countdown 기반 독립 실험. LIVE_EVENTS.md 참조. 관전 PC의 127.0.0.1:34243 TCP를 선택 수신하여 용/바론/전령/유충 이벤트 단위 누락 보충, 유충 개체별 카운트, 중복/탐색 방어. 기본 OCR 및 수동 보정 유지, StartLiveEvents.cmd는 OCR 없이 검증. 기존 설정 자동 변경/선수 PC/외부 중계 없음. Python 176건, Node 4개 통과. 실제 LiveEvents 지원/패킷/시각/연결 및 OBS 현장 미검증; 수신 전 과거 이벤트 및 시각 차이에 의한 누락/중복 가능. LCU 기록 타임라인 별도 후속 실험. 병합 보류.

## 밴픽 표시와 세션 불러오기 · fix/draft-session
기존 /draft는 미입력 시 팀명, 밴픽 편집에서 한 칸 이상 반영하면 전체 화면, 초기화하면 팀명으로 전환. 팀명 고정은 /draft?labels=1, 전체 고정은 /draft-full. 확정 픽·밴 불러오기 후 확인하고 Enter로 반영. 팀당 최대 5명, 팀 필드 누락 시 표준 셀 범위로 구분 가능한 경우만 허용. 관전자 LCU 세션 미제공 시 수동 입력. Python 177건 및 Node 4개 통과. 실제 관전 세션과 OBS 확인 전 병합 보류.

## 전령 테두리 · fix/herald-frame
아이템 알림과 가로 좌표 보정 공유, 안쪽 발광, ?eyeGuide=1 가이드 추가. Python 177건과 Node 4개 통과. OBS 실측 필요. REHEARSAL.md 참고.

## 장로 버프 · fix/elder-buff
장로 처치 팀 누락 시 일치하는 어시스트 진영 활용, 확인된 버프 150초 유지, 수동 타이머 만료 후 자동 복귀. Python 180건 및 Node 4개 통과. 처치 기록과 배너 모두 누락되면 수동 입력 필요. OBS 실측 대기.

## 용 종류 깜빡임 · fix/drake-icon-stability
송출에서 OCR 누락 시 같은 타이머의 종류 유지, 생성 후 8초 유예. 같은 주기 내 다른 종류는 서로 다른 경기 초에 재확인. 처치 및 새 주기 전환 시 기존 종류 해제. Python 182건 및 Node 4개 통과. 실측 대기.

## 용 집계 · fix/drake-count-merge
API와 화면의 서로 다른 용 처치를 시간별로 통합. 15초 이내 중복 제거, 팀만 확인 시 일반 아이콘. 처치 팀 미확인은 편집 필요. Python 186건과 Node 4개 통과. OBS 실측 대기.

## 킬 알림 움직임 · fix/kill-feed-motion
기존 행 유지, 등장 285ms, 퇴장 175ms, 빈자리 이동 260ms. 리플레이와 연결 해제 시 즉시 초기화. Python 186건 및 Node 4개 통과. OBS에서 실제 움직임 확인 필요.

## 용 배너와 타이머 연결 · fix/drake-live-credit
4초 이내 팀 배너와 새 재생성 타이머 연결. 제어판 API·OCR·송출 집계 확인 및 누락 용 1마리 추가/취소. 자동 모드에서 OBS 경기 화면 연결 후 사용. 최근 180초 중복 보정 차단. Python 188건, Node 4개 통과. 실제 PC 및 OBS 확인 대기.

## #46 초상화 공통 위치 · fix/portrait-shared-anchor
전령과 아이템 가로·세로 기준 및 배율 통합. REHEARSAL.md 동시 가이드 참고. 실제 관전 화면 위치 실측 대기.

## #47 바론 버프 · feature/baron-buff
팀별 180초 표시와 수동 보정, 장로 동시 표시, 되감기·복귀 검사. #46 포함 Python 190건 및 Node 4개 통과. 개별 사망 추적 제외, 관전과 OBS 검증 대기.

## 2026-12-29 미니맵 상단 로고 자동 정렬
feature/minimap-auto-fit (#50 기반). 첫 유효 타이머 OCR로 경기별 한 번 배치. 실패 시 기본값 유지.
Python 191건과 Node 4개 통과. Windows 관전에서 기본·확대 크기별 로고 정렬과 OBS 복귀 검증 후 병합.

## 2026-12-29 세트 스코어
feature/set-score (#51 기반). 인게임 양쪽 승수 기본 표시, 제어판 수동 적용. 팀명 기준 진영 교환과 초기화 검사. Python 192건 및 Node 4개 통과. Windows OBS 확인 대기.

## KDA 토글
feature/kda-toggle (#52 기반). KDA 수동 켜기·끄기, 골드 비교 10초 유지. Python 192건 및 Node 4개 통과. Windows OBS 확인 대기.

## 장면별 운영 탭
feature/scene-tabs (#53 기반). 대기·밴픽·경기·결과·MVP 탭과 명시적 OBS 전환 버튼. Python 194건 및 Node 4개 통과. Windows 배율과 OBS 실제 송출 확인 대기.

## 세트 승수 원형 표시
feature/set-score-dots (#54 기반). 팀별 원 두 개를 위부터 채움. 0·1·2승과 초기화 검사 포함 Python 194건 및 Node 4개 통과. OBS 가독성 확인 대기.

## 실시간 자동 밴픽
feature/live-draft (#55 기반). 밴픽 탭에서 시작, LCU 확정 내역과 타이머 자동 송출. Python 199건 및 Node 4개 통과. 관전자 양 팀 정보 및 타이머와 OBS 지연 실기 검증 대기.

## 자동 밴픽 수신 진단
fix/live-draft-diagnostics (#56 기반). 팀 목록·액션·챔피언 오류 구분, 대체 팀 표기 및 단일 목록 호환. Python 202건 및 Node 4개 통과. 실제 관전자 응답 확인 필요.

## 밴픽 팀 구분 보완
fix/draft-team-codes (#57 기반). 1·2 및 0·1 코드와 슬롯 교차 확인. Python 204건 및 Node 4개 통과. 실제 관전자 검증 대기.

## 소규모 밴픽 진영 판정
fix/draft-small-sides (#58 기반). 동일 슬롯 대역에서 코드 1 블루 및 2 레드로 가정. Python 205건 및 Node 4개 통과. 실제 양측 첫 밴 대조 필요.

## 밴픽 선택 중 표시
feature/draft-hover (#59 기반). 진행 중인 픽만 별도 표시, 누락 시 확정 전용 유지. Python 206건, Node 4개 통과. 실제 관전자 hover 수신과 OBS 검증 대기.

## 교전 감지 KDA
feature/combat-kda (#60 기반). 선택식 화면 근접 감지와 킬·오브젝트 신호, 안정 8게임초 후 표시. Python 208건 및 Node 4개 통과. Windows 관전 체력 바 색상·배율·부하와 OBS 실측 대기.

## 오른쪽 킬 알림
feature/kill-feed-rise (#61 기반). 멀티킬 별도 알림 제거, 최신 행 상단 등장과 기존 행 하향 이동. Python 208건 및 Node 4개 통과. OBS 실측 대기.

## KDA 근접 및 체력 감소
feature/kda-health (#62 기반). 근접과 체력 바 감소를 동시에 확인. Python 208건 및 Node 4개 통과. 관전 화면 실측 대기.

## 유충 빠른 조작
fix/grub-controls (#63 기반). 경기 실시간 조작 탭에 블루·레드 유충 −1/+1/자동, 현재 카운트 표시. 수동 조정 시 해당 팀 값만 고정, 자동 해제 및 경기 초기화 검사. Python 212건과 Node 4개 통과. Windows GUI 및 실제 OBS 검증 대기.

## 좌우 관전자 초상화 및 로고 배치
feature/side-portrait-layout (#64 기반). 제공된 16:9 화면 기준 팀별 세로 슬롯, 구매 알림 가로 나열, 전령 공통 좌표, KDA 중 구매 유지, 로고 좌하단과 킬 피드 안쪽 이동. Python 212건 및 Node 4개 통과. 화면·OBS 실측 대기.

## 바론 버프 복구
fix/baron-recovery (#65 기반). 일반 용처럼 새 타이머와 배너를 결합하고 API 우선 적용. 팀 미확인 표시 및 수동 지정 지원. 바론 문구 전용 판독이 없어 동시 알림 시 오인 가능. Python 216건, Node 4개 통과. Windows 관전 및 OBS 실측 대기.

## 최근 3분 전황
feature/recent-fight (#66 기반). 미니맵 위 API 킬·포탑·용·바론 비교. API 미전송 처치는 누락 가능. Python 217건 및 Node 4개 통과. OBS 실측 대기.

## 미니맵 통계 순환
feature/minimap-stats (#67 기반). 경기 8초 간격, 누락 지표 생략. 최신 Data Dragon 가격은 경기 패치와 다를 수 있음. Python 217건 및 Node 4개 통과. OBS 실측 대기.

## 용 집계 보완 (2026-12-29)
[Hanbit Drake]의 final, api, ocr, credits를 실제 팀별 처치 순서와 대조. 첫 용 선택, API 지연, 리플레이 복귀, 보정 취소 후 확인.
