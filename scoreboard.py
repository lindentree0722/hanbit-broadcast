"""Read-only localhost scoreboard. Start once per match."""
import argparse
import http.client
import json
import math
import os
import ssl
import threading
import time
from spectator import ObjectiveLog, complete_history, extract, history, merge_events
from timeline import Timeline, monitor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from broadcast_state import BroadcastState, DEFAULT_LABELS
from graphics_config import load as load_graphics, default, CONFIG
from urllib.parse import urlsplit


from roster import sizes as roster_sizes

def parse(data, require_full=False):
    sizes = roster_sizes(data["allPlayers"])
    clock = data["gameData"]["gameTime"]
    if type(clock) not in (float, int) or not 0 <= clock <= 86400:
        raise ValueError("clock")
    teams = {"ORDER": [], "CHAOS": []}
    for player in data["allPlayers"]:
        kills = player["scores"]["kills"]
        if type(kills) is not int or not 0 <= kills <= 999:
            raise ValueError("kills")
        teams[player["team"]].append(kills)
    if (require_full and sizes != (5,5)) or any(sum(v)>999 for v in teams.values()):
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


def read_game(log=None, purchases=None, blocked=False, live=None, position=None):
    data = _read_api("allgamedata", 1)
    frame = parse(data)
    if log is not None:
        counts = roster_sizes(data["allPlayers"])
        if getattr(log,"counts",counts) != counts:
            raise ValueError("roster changed; restart collection")
        log.counts = counts
    # The two endpoints can disagree even when both contain GameStart.
    try:
        extra = history({"events": _read_api("eventdata", .3)})
    except (OSError, http.client.HTTPException, TypeError, ValueError, AttributeError):
        extra = []
    try:
        now = data["gameData"]["gameTime"]
        events = merge_events(history(data), extra, through=now)
        # Seeking or joining late can yield GameStart followed by only a few
        # recent events. The scoreboard gives an independent completeness check.
        kills = frame["blue_kills"] + frame["red_kills"]
        partial = (not complete_history(events) or
                   sum(e.get("EventName") == "ChampionKill" for e in events) < kills)
        if log is not None:
            count = len(events)
            events = log.combine(data, events)
            partial = partial or len(events) > count
        if live is not None:
            from live_events import supplement
            rows = live.sample(data,blocked or (position is not None and abs(position-now)>2))
            audit = {}
            events, added = supplement(events,rows,data,audit=audit)
            partial = partial or added
        frame["hud"] = extract(dict(data, events={"Events": events}), partial=partial)
        if live is not None:
            frame["hud"]["liveEvents"] = dict(status=live.status,count=len(rows),audit=audit)
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError):
        pass  # Bad optional telemetry must not interrupt the score.
    if purchases is not None and "hud" in frame:
        try:
            notices = purchases.sample(data["allPlayers"], frame["clock"], blocked)
            if not blocked and getattr(purchases, 'recent', None):
                frame["hud"]["recentItems"] = [e for e in purchases.recent if e['at'] <= frame['clock']]
            if notices:
                frame["hud"]["purchases"] = notices
        except (ValueError, TypeError, AttributeError, KeyError):
            purchases.__init__()
    return frame


def collect(state, stop, reader=read_game, timeline=None):
    generation = None
    live = None
    try:
        while not stop.is_set():
            if state.snapshot()['waiting']:
                if live:
                    live.suspend()
                stop.wait(.5)
                continue
            current = state.generation()
            if generation != current:
                if live:
                    live.close()
                generation = current
                log = ObjectiveLog()
                from legendary import Purchases
                purchases = Purchases()
                live = None
                if reader is read_game and os.environ.get("HANBIT_LIVE_EVENTS") == "1":
                    from live_events import LiveEvents
                    live = LiveEvents()
            try:
                if reader is read_game:
                    effects = timeline.snapshot(include_position=True) if timeline else {}
                    frame = read_game(log, purchases, bool(effects.get("replay") or effects.get("cue")), live, effects.get("position"))
                else:
                    frame = dict(reader())
                hud = frame.pop("hud", None)
                if not stop.is_set():
                    if state.accept(frame, generation, hud) and timeline is not None:
                        timeline.sample(frame["clock"], source="game")
            except (OSError, http.client.HTTPException, KeyError, ValueError, TypeError, OverflowError):
                if live:
                    live.suspend()
            stop.wait(.5)
    finally:
        if live:
            live.close()


from objective_clock import merge_drakes


def vision_hud(hud, values, effects, clock):
    # Never forward a pending capture alert inside the timer packet.
    result = dict(hud or {}, vision={k:v for k,v in values.items() if k not in ('baronEvent','drakeEvent','seenDragons','drakeRows')})
    # Suppress conflicting OCR only for slots with an API countdown.
    # Before 20:00 the same pit also shows grubs and herald.
    timers = result.get('timers', {})
    vision = result['vision']
    if timers.get('바론') is not None:
        vision.pop('baron', None)
        if clock >= 1200:
            vision['pit'] = 'baron'
    if any(timers.get(name) is not None for name in ('용', '장로')):
        if not vision.get('dragon') or '장로' in timers:
            vision.pop('kind', None)
        for key in ('dragon', 'centered'):
            vision.pop(key, None)
    # Separate lower bounds: never sum two feeds describing the same kill.
    if values.get('elderBuff'):
        result.setdefault('elderBuff', values['elderBuff'])
    seen = values.get('seenDragons')
    if values.get('drakeRows'):
        result['observedDrakes']=values['drakeRows']
        teams=merge_drakes(result.get('drakeRows',[]),values['drakeRows'],clock)
        if teams!=result.get('dragons') and any(teams):
            result['dragons']=teams
            result['partial']=sorted(set(result.get('partial',[])) | {'dragons'})
    elif seen:
        api = result.get('dragons') or [[], []]
        if any(len(seen[i]) > len(api[i]) for i in range(2)):
            result['dragons'] = [max(api[i],seen[i],key=len) for i in range(2)]
            result['partial'] = sorted(set(result.get('partial', [])) | {'dragons'})
    if effects.get('replay') or effects.get('cue'):
        return result
    if values.get('baronBuff') and not result.get('baronBuff'):
        buff = values['baronBuff']
        result['baronBuff'] = dict(buff,at=result.get('baronAt',buff['at']))
    for key,kinds in [('drakeEvent',('용','장로')),('baronEvent',('바론',))]:
        event = values.get(key)
        if not event or not 0 <= clock-event['at'] < 5:
            continue
        feed = list(result.get('feed', []))
        for index,item in enumerate(feed):
            if item.get('kind') in kinds:
                if item.get('side') is None and event.get('side') is not None:
                    feed[index] = dict(item,side=event['side'],element=event.get('element'))
                break
        else:
            feed = [event, *feed[:3]]
        result['feed'] = feed
    return result


class Board(BaseHTTPRequestHandler):
    html = Path(__file__).with_name("scoreboard.html").read_bytes()

    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            body, mime = self.html, "text/html"
        elif path in ("/anseong.webp", "/hanbit-2026.webp"):
            body, mime = Path(__file__).with_name("assets").joinpath(path[1:]).read_bytes(), "image/webp"
        elif path == "/replay-badge":
            body = (self.html.split(b'<main class="bar match"')[0]
                    .replace(b'id="badge" hidden',b'id="badge"')
                    .replace(b'id="curtain"',b'id="curtain" class="show"')
                    .replace(b'<em></em>',b'<em>REPLAY</em>'))
            mime = "text/html"
        elif path == "/broadcast.css":
            body, mime = Path(__file__).with_name("broadcast.css").read_bytes(), "text/css"
        elif path == "/draft-full":
            body, mime = Path(__file__).with_name("draft_full.html").read_bytes(), "text/html"
        elif path == "/draft":
            body, mime = Path(__file__).with_name("draft.html").read_bytes(), "text/html"
        elif path == "/graphics":
            body, mime = Path(__file__).with_name("graphics.html").read_bytes(), "text/html"
        elif path == "/scene-state":
            data = self.server.broadcast.scene_data(load_graphics() or default())
            wins = self.server.series
            names = [t['name'] for t in data['teams']]
            series = [wins[name] for name in names] if set(names)==set(wins) else [0,0]
            data = dict(series=series,stage=data["stage"], teams=[dict(name=t["name"]) for t in data["teams"]],
                        result=data["result"], draft=data["draft"], draftMs=data.get("draftMs"),
                        draftHover=data.get("draftHover"))
            body, mime = json.dumps(data, ensure_ascii=False).encode(), "application/json"
        elif path in ("/graphics-state", "/waiting-state"):
            data = load_graphics()
            if data is None and not CONFIG.exists():
                data = default()
                blue, red, data["stage"] = self.server.broadcast.snapshot()["labels"]
                data["teams"][0]["name"], data["teams"][1]["name"] = blue, red
            if data is not None and path == "/waiting-state":
                data = dict(data, countdown=self.server.countdown.snapshot())
            if data is not None:
                data['mvp'] = self.server.broadcast.mvp_card(data.get('mvp'))
            body, mime = json.dumps(data, ensure_ascii=False).encode(), "application/json"
        elif path == "/overlay":
            state = self.server.broadcast
            snap = state.snapshot(include_hud=True)
            effects = self.server.timeline.snapshot(include_position=True) if not snap["hidden"] else {"cue": None, "replay": False}
            position = effects.pop("position", None)
            score, hud = snap["output"], snap["hud"]
            hud = self.server.compare.project(snap,hud,effects)
            # Both clocks must agree after a seek. A delayed stats poll may
            # still describe the other side of the transition.
            returning = (effects["cue"] or {}).get("label") == "LIVE"
            if effects["replay"] or (returning and snap["mode"] == "auto"):
                if (snap["mode"] != "auto" or not score or position is None
                        or abs(score["clock"] - position) > 2):
                    score = hud = None
                elif effects["replay"] and hud:
                    hud = dict(hud, feed=[])
            # During a seek the score can be unavailable for two samples.
            # Never reuse a countdown from the other side of the jump.
            if (score is None and position is not None and not snap["hidden"]
                    and snap["age"] is not None and snap["age"] < 3):
                effects["syncTimers"] = {title: math.ceil(deadline-position)
                                         for title, deadline in (("용", 300), ("바론", 1200))
                                         if position < deadline}
            sample = self.server.vision
            if sample and score and snap["mode"] == "auto":
                stamp, clock, values, generation = sample
                if (generation == snap['generation'] and time.monotonic()-stamp < 1
                        and abs(clock-score["clock"]) <= 1):
                    from objective_clock import at_tick
                    hud = vision_hud(hud, at_tick(values, clock, score["clock"]), effects, score["clock"])
            if score and hud and snap['mode']=='auto' and not effects['replay'] and not (effects['cue'] and not returning):
                credit = self.server.first_credit
                if (credit and credit[0]==snap['generation'] and score['clock']>=credit[1]
                        and not any(hud.get('dragons') or [])):
                    teams = [[],[]]
                    teams[credit[2]].append(credit[3])
                    hud = dict(hud,dragons=teams)
                gen, credits = self.server.drake_credits
                credits = credits if gen==snap['generation'] else ()
                if credit and credit[0]==snap['generation'] and score['clock']>=credit[1]:
                    credits = (dict(at=credit[1],side=credit[2],element=credit[3]),*credits)
                hud = self.server.objectives.project(snap['generation'],score['clock'],hud,credits)
                selected_gen, first = self.server.first_drake
                if first and selected_gen == snap['generation'] and not hud.get('firstDone') and not any(hud.get('dragons') or []):
                    hud = dict(hud,vision=dict(hud.get('vision') or {},kind=first))
            if hud and 'notices' in hud:
                muted = self.server.muted
                rows = [] if effects['replay'] or effects['cue'] else [
                    e for e in hud['notices'] if e['text'] not in muted]
                hud = dict(hud, notices=rows[:2])
            if score and not effects["replay"] and not effects["cue"]:
                self.server.baron_status=(snap['generation'],score['clock'],(hud or {}).get('baronAt'))
            if not effects["replay"]:
                score,hud = self.server.edits.project(snap["generation"],score,hud)
            if score and hud and not effects['replay'] and snap['generation']==state.generation():
                previous = getattr(self.server, 'drake_status', None)
                self.server.drake_status=(snap['generation'],score['clock'],hud.get('dragons') or [[],[]],
                                          hud.get('drakeRows',[]),hud.get('observedDrakes',[]))
                gen, _, counts, api, observed = self.server.drake_status
                if (not previous or previous[0] != gen or previous[2:] != (counts, api, observed)):
                    print('[Hanbit Drake]', score['clock'], 'final', counts,
                          'api', api, 'ocr', observed, 'credits', self.server.drake_credits[1],
                          flush=True)
            if score:
                teams = score['labels'][:2]
                wins = self.server.series
                effects['series'] = [wins[t] for t in teams] if set(wins)==set(teams) else [0,0]
            fit = getattr(self.server, 'minimap', None)
            if fit and fit[0] == snap['generation']:
                effects['minimap'] = fit[1]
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
    def reset_match(self, effects):
        self.timeline.enable(False)
        self.state.set_labels(self.state.snapshot()["labels"],next_match=True)
        self.http.drake_credits = (None,())
        self.http.first_credit = None
        self.http.first_drake = (None,None)
        self.http.vision = None
        self.http.compare.hide()
        self.timeline.enable(effects)
        self.state.resume_auto()

    def __init__(self, state=None, port=8765, reader=read_game, timeline_reader=None, countdown_path=None):
        self.state = state or BroadcastState()
        self.stop = threading.Event()
        self.http = ThreadingHTTPServer(("127.0.0.1", port), Board)
        self.http.broadcast = self.state
        self.http.series = {}
        from countdown import CountdownManager
        self.countdown = self.http.countdown = CountdownManager(countdown_path)
        self.http.muted = frozenset()
        from comparison import Comparison
        self.http.compare = Comparison()
        from score_editor import Edits
        self.http.edits = Edits()
        self.http.drake_credits = (None,())
        self.http.first_credit = None
        self.http.first_drake = (None,None)
        self.http.vision = None
        from objective_clock import LiveObjectives
        self.http.objectives = LiveObjectives()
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
