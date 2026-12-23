"""Read-only localhost 5v5 scoreboard. Start once per match."""
import argparse
import http.client
import json
import math
import ssl
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from match_state import Match
from graphics_config import load as load_graphics
from urllib.parse import urlsplit


def parse(data):
    clock = data["gameData"]["gameTime"]
    if type(clock) not in (float, int) or not 0 <= clock <= 86400:
        raise ValueError("clock")
    teams = {"ORDER": [], "CHAOS": []}
    for player in data["allPlayers"]:
        kills = player["scores"]["kills"]
        if type(kills) is not int or not 0 <= kills <= 999:
            raise ValueError("kills")
        teams[player["team"]].append(kills)
    if any(len(v) != 5 or sum(v) > 999 for v in teams.values()):
        raise ValueError("incomplete teams")
    return dict(clock=math.floor(clock), blue_kills=sum(teams["ORDER"]),
                red_kills=sum(teams["CHAOS"]))


def read_game():
    # Only the self-signed local client. No proxies, redirects or credentials.
    conn = http.client.HTTPSConnection("127.0.0.1", 2999, timeout=1,
                                      context=ssl._create_unverified_context())
    try:
        conn.request("GET", "/liveclientdata/allgamedata")
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("client unavailable")
        return parse(json.loads(response.read(4194304)))
    finally:
        conn.close()


def collect():
    match = Match(":memory:", "session")
    while True:
        try:
            frame = read_game()
            now = time.time()
            if all(match.update(k, v, now) for k, v in frame.items()):
                Board.latest = (time.monotonic(), frame)
        except (OSError, http.client.HTTPException, KeyError, ValueError, TypeError):
            pass
        time.sleep(.5)


class Board(BaseHTTPRequestHandler):
    latest = (-math.inf, {})
    labels = ["BLUE", "RED", "한빛제 결승"]
    html = Path(__file__).with_name("scoreboard.html").read_bytes()

    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            body, mime = self.html, "text/html"
        elif path == "/graphics":
            body, mime = Path(__file__).with_name("graphics.html").read_bytes(), "text/html"
        elif path == "/graphics-state":
            body, mime = json.dumps(load_graphics(), ensure_ascii=False).encode(), "application/json"
        elif path == "/state":
            stamp, frame = self.latest
            data = dict(frame, labels=self.labels) if time.monotonic()-stamp < 3 else None
            body, mime = json.dumps(data).encode(), "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name, default in zip(("blue", "red", "stage"), Board.labels):
        parser.add_argument("--"+name, default=default)
    args = parser.parse_args()
    Board.labels = [args.blue, args.red, args.stage]
    with HTTPServer(("127.0.0.1", 8765), Board) as server:
        threading.Thread(target=collect, daemon=True).start()
        print("OBS: http://127.0.0.1:8765/  |  Ctrl+C to stop")
        server.serve_forever()
