import json
import math
import sqlite3


class Memory:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS records(
            run TEXT, candidate TEXT, payload TEXT NOT NULL,
            PRIMARY KEY(run, candidate))""")

    def save(self, run, event):
        loc = event.get("location") or {}
        xy = loc.get("xy_m")
        proof = event.get("evidence")
        if not (event.get("event") == "target_confirmed" and event.get("candidate")
                and loc.get("frame") and isinstance(xy, list) and len(xy) == 2
                and all(type(x) in (int, float) and math.isfinite(x)
                        for x in [*xy, event.get("time_s")])
                and isinstance(proof, list) and event.get("observation_id") in proof):
            raise ValueError("missing confirmation evidence")
        with self.db:
            self.db.execute("INSERT INTO records VALUES (?, ?, ?)",
                            (run, event["candidate"], json.dumps(event)))
        return "r1"  # One target per run.

    def recall(self, run):
        return [json.loads(row[0]) for row in self.db.execute(
            "SELECT payload FROM records WHERE run=?", (run,))]
