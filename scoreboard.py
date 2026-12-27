"""Read-only localhost 5v5 scoreboard. Start once per match."""
import argparse
import http.client
import json
import math
import ssl
import threading
import time
from spectator import extract, history, complete_history
from timeline import Timeline, monitor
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


def _read_api(endpoint, timeout):
    # Only the self-signed local client. No proxies, redirects or credentials.
    conn = http.client.HTTPSConnection("127.0.0.1", 2999, timeout=timeout,
                                      context=ssl._create_unverified_context())
    try:
        conn.request("GET", "/liveclientdata/" + endpoint)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("client unavailable")
        return json.loads(response.read(4194304))
    finally:
        conn.close()


def read_game():
    data = _read_api("allgamedata", 1)
    frame = parse(data)
    events = history(data)
    try:
        hud = frame["hud"] = extract(data)
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError):
        return frame  # Bad optional telemetry must not interrupt the score.

    # A GameStart entry alone does not guarantee all objective kills are
    # present. Consult the dedicated log when the combined feed lacks a timer.
    if complete_history(events) and None not in hud["timers"].values():
        return frame

    def objectives(rows):
        return {(e["EventName"], e["EventTime"]) for e in rows
                if e.get("EventName") in ("DragonKill", "BaronKill")
                and e["EventTime"] <= data["gameData"]["gameTime"]}

    try:
        extra = _read_api("eventdata", .3)
        full = history({"events": extra})
        known, found = objectives(events), objectives(full)
        if complete_history(full) and known <= found and len(full) >= len(events):
            frame["hud"] = extract(dict(data, events=extra))
        elif found - known:
            # Use partial records only for the affected objective. A missing
            # dragon team must not wipe out an independently verified Baron.
            added = found - known
            combined = events + [e for e in full if (e.get("EventName"), e["EventTime"]) in added]
            timers = extract(dict(data, events={"Events": combined}), partial=True)["timers"]
            if any(kind == "BaronKill" for kind, _ in added):
                hud["timers"]["바론"] = timers["바론"]
            if any(kind == "DragonKill" for kind, _ in added):
                hud["timers"] = {**timers, "바론": hud["timers"]["바론"]}
                hud["dragons"] = None
    except (OSError, http.client.HTTPException, TypeError, ValueError, KeyError, AttributeError, OverflowError):
        pass  # Keep the original snapshot when the optional endpoint fails.
    return frame


def collect(state, stop, reader=read_game, timeline=None):
    while not stop.is_set():
        generation = state.generation()
        try:
            frame = dict(reader())
            hud = frame.pop("hud", None)
            if not stop.is_set():
                if state.accept(frame, generation, hud) and timeline is not None:
                    timeline.sample(frame["clock"], source="game")
        except (OSError, http.client.HTTPException, KeyError, ValueError, TypeError, OverflowError):
            pass
        stop.wait(.5)


class Board(BaseHTTPRequestHandler):
    html = Path(__file__).with_name("scoreboard.html").read_bytes()

    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            body, mime = self.html, "text/html"
        elif path == "/anseong.webp":
            body, mime = Path(__file__).with_name("assets").joinpath("anseong.webp").read_bytes(), "image/webp"
        elif path == "/broadcast.css":
            body, mime = Path(__file__).with_name("broadcast.css").read_bytes(), "text/css"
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
            snap = state.snapshot(include_hud=True)
            effects = self.server.timeline.snapshot(include_position=True) if not snap["hidden"] else {"cue": None, "replay": False}
            position = effects.pop("position", None)
            score, hud = snap["output"], snap["hud"]
            # Both clocks must agree after a seek. A delayed stats poll may
            # still describe the other side of the transition.
            returning = (effects["cue"] or {}).get("label") == "LIVE"
            if effects["replay"] or (returning and snap["mode"] == "auto"):
                if (snap["mode"] != "auto" or not score or position is None
                        or abs(score["clock"] - position) > 2):
                    score = hud = None
                elif effects["replay"] and hud:
                    hud = dict(hud, feed=[])
            body = json.dumps(dict(score=score, hud=hud, **effects)).encode()
            mime = "application/json"
        elif path == "/state":
            data = self.server.broadcast.snapshot()["output"]
            body, mime = json.dumps(data).encode(), "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", mime if mime.startswith("image/") else mime+"; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class BroadcastServer:
    def __init__(self, state=None, port=8765, reader=read_game, timeline_reader=None):
        self.state = state or BroadcastState()
        self.stop = threading.Event()
        self.http = ThreadingHTTPServer(("127.0.0.1", port), Board)
        self.http.broadcast = self.state
        self.timeline = self.http.timeline = Timeline()
        self.watcher = None
        if reader is read_game or timeline_reader is not None:
            args = (self.timeline, self.stop) + ((timeline_reader,) if timeline_reader else ())
            self.watcher = threading.Thread(target=monitor, args=args, daemon=True)
        self.reader = reader
        self.address = "http://127.0.0.1:" + str(self.http.server_port)
        self.worker = threading.Thread(target=collect, args=(self.state, self.stop, self.reader, self.timeline), daemon=True)
        self.web = threading.Thread(target=self.http.serve_forever, kwargs={"poll_interval": .1}, daemon=True)

    def start(self):
        self.web.start()
        if self.watcher:
            self.watcher.start()
        self.worker.start()

    def close(self):
        self.stop.set()
        if self.web.is_alive():
            self.http.shutdown()
            self.web.join()
        self.http.server_close()
        if self.watcher and self.watcher.is_alive():
            self.watcher.join(1)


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
