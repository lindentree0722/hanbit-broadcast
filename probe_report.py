"""Offline report only. Never publish diagnostic samples to Match."""
import json
import sys


def summarize(report):
    if report.get("version") != 1 or report.get("mode") not in ("observer", "replay"):
        raise ValueError("unknown report")
    rows = report["samples"]
    if len(rows) != 3:
        raise ValueError("expected three samples")
    result = {"mode": report["mode"]}
    for key in ("playback", "all", "game", "players", "events"):
        result[key] = sum(row.get(key) == "ok" for row in rows)
    for key in ("replayTime", "gameTime", "allTime"):
        times = [row.get(key) for row in rows]
        valid = all(type(t) in (int, float) and 0 <= t <= 86400 for t in times)
        result[key] = ("incomplete" if not valid else "advancing"
                       if times[0] < times[1] < times[2] else "check playback")
    for key in ("kda", "cs", "items", "totalGold", "damage"):
        result[key + "_full_frames"] = sum(
            all(row["teams"][side].get("players") == 5 and
                row["teams"][side].get(key) == 5 for side in ("ORDER", "CHAOS"))
            for row in rows)
    return result


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig") as stream:
        print(json.dumps(summarize(json.load(stream)), indent=2))
