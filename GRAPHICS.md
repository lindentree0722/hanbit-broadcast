# 방송 그래픽 패키지
Python 3.10 이상, 추가 패키지 없음. 기존 경기 수집 서버에서 함께 작동한다.

1. `local` 폴더를 만들고 `graphics.example.json`을 `local/graphics.json`으로 복사한다.
2. 운영진이 확인한 팀·선수명·대진표·해설진만 입력한다. 공개 저장소에는 실제 명단 및 영상 업로드 금지.
3. `python scoreboard.py`를 실행한다.
4. OBS 브라우저 소스 크기는 1920×1080. 다음 로컬 주소를 장면별로 등록한다.

| 장면 | 주소 |
|---|---|
| 대기 | http://127.0.0.1:8765/graphics?screen=waiting |
| 선수 소개 | http://127.0.0.1:8765/graphics?screen=roster |
| 대진표 | http://127.0.0.1:8765/graphics?screen=bracket |
| 해설 | http://127.0.0.1:8765/graphics?screen=casters |
| 결과 | http://127.0.0.1:8765/graphics?screen=result |
| MVP | http://127.0.0.1:8765/graphics?screen=mvp |
| 전환 미리보기 | http://127.0.0.1:8765/graphics?screen=transition |

결과 화면은 운영자가 winner(0=블루, 1=레드), kills(블루/레드 배열), clock(초)을 직접 입력한다.
MVP는 name/team/role/note 및 선택 kda 문자열. start는 경기 시작의 Unix 초 또는 null. 명단은 팀당 최대 5명, 대진은 최대 7경기. 대진 결과와 단계는 문자열로 입력한다.
설정 파일을 수정하면 1초 주기로 반영한다. 미확정 항목은 null이나 빈 배열로 유지한다. 오류 시 준비 중 화면으로 전환.
`&demo=1`을 주소 뒤에 붙이면 명확히 예시라고 표시된 테스트 데이터를 사용한다. 실제 방송에서는 제거해야 한다. graphics.html을 브라우저에서 직접 열고 주소 뒤에 ?screen=roster&demo=1 등을 붙여도 예시 확인 가능.

전환은 1초 내외 CSS 초안이며 OBS Stinger 영상 또는 장면 트리거는 아직 미구현.
실제 OBS 및 내장 GPU 성능, 폰트, 레이아웃 시각 검사는 미실시. Node 모의 DOM과 HTTP 조회 및 Python 단위 테스트를 통과했다.
