"""Read-only localhost 5v5 scoreboard. Start once per match."""
import argparse
import http.client
import json
import math
import ssl
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from broadcast_state import BroadcastState, DEFAULT_LABELS
from graphics_config import load as load_graphics, default, CONFIG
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


def collect(state, stop, reader=read_game):
    while not stop.is_set():
        generation = state.generation()
        try:
            frame = reader()
            if not stop.is_set():
                state.accept(frame, generation)
        except (OSError, http.client.HTTPException, KeyError, ValueError, TypeError, OverflowError):
            pass
        stop.wait(.5)


class Board(BaseHTTPRequestHandler):
    html = Path(__file__).with_name("scoreboard.html").read_bytes()

    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.path != "/covered" or self.headers.get("Content-Length") != "32":
            self.send_error(400)
            return
        token = self.rfile.read(32).decode("ascii", "replace")
        self.send_response(204 if self.server.broadcast.wipe.acknowledge(token) else 409)
        self.end_headers()

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            body, mime = self.html, "text/html"
        elif path == "/draft":
            body, mime = Path(__file__).with_name("draft.html").read_bytes(), "text/html"
        elif path == "/graphics":
            body, mime = Path(__file__).with_name("graphics.html").read_bytes(), "text/html"
        elif path == "/graphics-state":
            data = load_graphics()
            if data is None and not CONFIG.exists():
                data = default()
                blue, red, data["stage"] = self.server.broadcast.snapshot()["labels"]
                data["teams"][0]["name"], data["teams"][1]["name"] = blue, red
            body, mime = json.dumps(data, ensure_ascii=False).encode(), "application/json"
        elif path == "/overlay":
            state = self.server.broadcast
            body = json.dumps(dict(score=state.snapshot()["output"], cue=state.wipe.poll())).encode()
            mime = "application/json"
        elif path == "/state":
            data = self.server.broadcast.snapshot()["output"]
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


class BroadcastServer:
    def __init__(self, state=None, port=8765, reader=read_game):
        self.state = state or BroadcastState()
        self.stop = threading.Event()
        self.http = ThreadingHTTPServer(("127.0.0.1", port), Board)
        self.http.broadcast = self.state
        self.reader = reader
        self.address = "http://127.0.0.1:" + str(self.http.server_port)
        self.worker = threading.Thread(target=collect, args=(self.state, self.stop, self.reader), daemon=True)
        self.web = threading.Thread(target=self.http.serve_forever, kwargs={"poll_interval": .1}, daemon=True)

    def start(self):
        self.web.start()
        self.worker.start()

    def close(self):
        self.stop.set()
        if self.web.is_alive():
            self.http.shutdown()
            self.web.join()
        self.http.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name, default in zip(("blue", "red", "stage"), DEFAULT_LABELS):
        parser.add_argument("--"+name, default=default)
    args = parser.parse_args()
    server = BroadcastServer(BroadcastState([args.blue, args.red, args.stage]))
    server.start()
    print("OBS:", server.address, "| Ctrl+C to stop")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        server.close()
