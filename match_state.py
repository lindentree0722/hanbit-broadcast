"""Offline match state. Call from one writer, using a stable ID per game."""
import json
import sqlite3
from math import isfinite

LIMITS = {"clock": 86400}
for side in ("blue", "red"):
    for field, maximum in dict(kills=999, gold=999999, towers=11, dragons=99).items():
        LIMITS[f"{side}_{field}"] = maximum


class Match:
    def __init__(self, database, game):
        if not isinstance(game, str) or not game.strip():
            raise ValueError("game ID required")
        self.db = sqlite3.connect(database)
        self.game = game
        self.db.execute("CREATE TABLE IF NOT EXISTS matches(id TEXT PRIMARY KEY, data TEXT NOT NULL)")
        row = self.db.execute("SELECT data FROM matches WHERE id=?", (game,)).fetchone()
        self.data = json.loads(row[0]) if row else {"fields": {}, "events": []}

    def save(self, data):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO matches VALUES (?,?)",
                            (self.game, json.dumps(data, allow_nan=False)))
        self.data = data

    def update(self, key, value, timestamp, source="api"):
        """Use Unix seconds. Release a manual lock with a manual None."""
        if key not in LIMITS or source not in ("manual", "api", "ocr"):
            raise ValueError("invalid field or source")
        if type(timestamp) not in (int, float) or not isfinite(timestamp) or timestamp < 0:
            raise ValueError("invalid timestamp")
        old = self.data["fields"].get(key)
        manual = source == "manual"
        if old and (timestamp < old["time"] or (old["source"] == "manual" and not manual)):
            return False
        if manual and value is None:
            source = "released"
        elif type(value) is not int or not 0 <= value <= LIMITS[key]:
            return False
        elif not manual and old and old["value"] is not None:
            delta = value - old["value"]
            seconds = timestamp - old["time"]
            if delta < 0 or (seconds == 0 and delta):
                return False
            if key.endswith("_gold") and delta > 5000 + 500 * seconds:
                return False
            if key == "clock" and delta > seconds + 2:
                return False
        record = dict(value=value, time=timestamp, source=source)
        self.save({**self.data, "fields": {**self.data["fields"], key: record}})
        return True

    def event(self, event_id):
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("event ID required")
        if event_id in self.data["events"]:
            return False
        self.save({**self.data, "events": self.data["events"] + [event_id]})
        return True

    def view(self, now):
        result = {}
        for key, record in self.data["fields"].items():
            age = now - record["time"]
            status = "manual" if record["source"] == "manual" else "fresh"
            if record["value"] is None or age < 0:
                status = "hidden"
            elif status != "manual" and age >= 3:
                status = "delayed" if age < 10 else "hidden"
            result[key] = dict(record, status=status,
                               value=None if status == "hidden" else record["value"])
        return result

    def close(self):
        self.db.close()


if __name__ == "__main__":
    demo = Match(":memory:", "demo")
    demo.update("blue_kills", 4, 100)
    demo.update("red_kills", 3, 100)
    for second in (100, 104, 111):
        print("DEMO", second, demo.view(second))
    demo.close()
