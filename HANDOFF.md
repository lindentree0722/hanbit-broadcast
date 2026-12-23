다음 작업은 P0 관전 진단 도구 작성이다. 사설 게임에서 공식 API 응답의 필드 가용성을 기록하고 원본 HUD와 대조한다. 실명과 계정 식별자는 저장하지 않는다. 외장 GPU 여부와 리허설 일정은 미확정이다.
develop에서 python -m unittest -v 실행. 경기별로 고유 ID와 단일 작성자를 사용한다. match_state.py의 지연 3초, 숨김 10초, 골드 급증 기준은 임시값이다. 실제 수집 주기와 비교할 것. 수동 해제는 manual + None. OCR은 다중 프레임 검증 후 전달해야 하며 해당 수집기는 아직 없다. 로컬과 원격 Git 이력이 다르므로 다음 작업은 원격 develop을 기준으로 진행한다.
먼저 HanbitProbe.cmd 결과를 분석한다. 리플레이와 사설 관전은 따로 기록한다. OCR은 필요한 원본 HUD 영역 확인 후에만 진행한다.
SCOREBOARD.md 참고. 실시간 5v5 raw API와 원본 HUD 대조 필요. 현재 골드·오브젝트 제외. 탐색 시 세션 재시작.
GRAPHICS.md 참조. local/graphics.json은 실제 명단 포함 가능하므로 Git 제외 유지. 다음은 Astra Light로 OBS와 사설 관전, OCR 실측 및 운영자 제어판 통합. 전환 영상·실시간 세부 통계·자동 MVP 후보는 아직 없음.

운영 제어판: DESKTOP.md 참고. `python desktop.py`로 실행. scoreboard.py CLI도 유지. BroadcastState는 킬·시간 전체 프레임을 원자적으로 관리하며, 수동 상태와 숨김 상태는 서로 독립이다. 현재 데이터는 메모리 전용으로 재실행 시 초기화된다. GUI 표시와 OBS/사설관전 실측은 아직 못 했다. 다음 우선 작업은 학교 PC 사설 관전·OBS 설치 및 장면/비상 전환 검증, 필요할 경우 OBS 연결 구현. 데이터 검증 결과에 따라 OCR 필요 여부 결정. GitHub 커넥터 설치 및 쓰기 권한 확인됨.
