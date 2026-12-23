# Phase 1 · 경기 데이터 진단
Windows PowerShell 5.1과 curl.exe가 있는 PC에서 쓰기 가능한 폴더에 HanbitProbe.cmd를 저장한다. 게임 화면이 나온 뒤 실행하고 리플레이는 1, 사설 관전은 2를 선택한다. 모드는 사용자가 붙이는 라벨이다. 재생을 유지하고 같은 폴더에 생긴 Hanbit-*.json을 확인한다. 원본 응답이나 이름은 저장하지 않는다. 자동 전송 없음. 공유 전 내용을 확인한다.

127.0.0.1:2999의 자체 서명 인증서 때문에 해당 GET 요청에서만 인증서 검증을 생략한다. 프록시와 리디렉션을 사용하지 않으며 게임 설정을 변경하지 않는다. 공식 문서 https://developer.riotgames.com/docs/lol
replay/playback, liveclientdata 아래 allgamedata, gamestats, playerlist, eventdata를 순차 조회한다. curl_7은 연결 실패, curl_28은 시간 초과, http_404는 경로 없음이다. Replay API는 기본 비활성이라 실패만으로 리플레이 여부를 판단할 수 없다.

python probe_report.py 파일명.json 으로 요약한다. 성공 횟수와 양 팀 5명 모두 해당 필드가 있는 표본 수를 분리한다. kda/cs/items/totalGold/damage는 필드 발견 인원이다. kills만 선수 킬 합이다. 골드와 피해량은 특정 키만 탐색하므로 0명이어도 다른 경로의 지원 여부는 미정이다. eventCounts는 시점별 누적 이벤트 건수이며 합산하지 않는다. 이벤트 미발생과 미지원은 구분해야 한다.
포탑·용 소유팀, 타이머, 골드 총액은 HUD 대조 전 확정하지 않는다. 보고서는 방송 입력으로 사용하지 않는다.
