"""Optional read-only League client queries. No proxy, redirects or request logs."""
import base64
import http.client
import json
import os
from pathlib import Path
import ssl

ROUTES = {
    'draft': '/lol-champ-select/v1/session',
    'result': '/lol-end-of-game/v1/eog-stats-block',
    'phase': '/lol-gameflow/v1/gameflow-phase',
    'champions': '/lol-game-data/assets/v1/champion-summary.json',
}


class Unavailable(Exception):
    pass


def read(route):
    path = ROUTES[route]
    root = Path(os.environ.get('HANBIT_LOL_DIR') or r'C:\Riot Games\League of Legends')
    if not root.is_absolute():
        raise Unavailable('설치 폴더의 절대 경로가 필요합니다.')
    try:
        app, pid, port, token, protocol = (root/'lockfile').read_text(encoding='utf8').strip().split(':')
        port = int(port)
        if (app != 'LeagueClient' or not pid.isdecimal() or not token or
                not 1024 <= port <= 65535 or protocol != 'https'):
            raise ValueError
    except (ValueError, OSError):
        raise Unavailable('롤 클라이언트 실행 여부와 HANBIT_LOL_DIR 설치 경로를 확인하세요.') from None
    conn = http.client.HTTPSConnection('127.0.0.1', port, timeout=2,
                                       context=ssl._create_unverified_context())
    try:
        auth = base64.b64encode(('riot:'+token).encode()).decode()
        conn.request('GET',path,headers={'Authorization':'Basic '+auth})
        response = conn.getresponse()
        if response.status != 200:
            raise Unavailable(f'{route} HTTP {response.status}')
        return json.loads(response.read(4194304))
    except (OSError, ValueError, http.client.HTTPException):
        raise Unavailable('롤 클라이언트 응답을 읽지 못했습니다.') from None
    finally:
        conn.close()
