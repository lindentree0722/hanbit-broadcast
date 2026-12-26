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
