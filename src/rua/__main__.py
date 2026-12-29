import argparse
import json
from pathlib import Path

from .agent import decide, run
from .ollama import propose
from .executor import Simulator
from .memory import Memory


def main():
    parser = argparse.ArgumentParser(description="Offline two-view red-object benchmark")
    parser.add_argument("--scenario", default="normal", choices=[
        "normal", "blocked", "stop_timeout", "lost", "stale", "not_found", "return_failed"])
    parser.add_argument("--db", default="rua.sqlite3")
    parser.add_argument("--policy", choices=["rule", "ollama"], default="rule")
    args = parser.parse_args()
    task = json.loads(Path("examples/find-red-object.json").read_text(encoding="utf8"))
    memory = Memory(args.db)
    try:
        report = run(Simulator(task, memory, args.scenario),
                     propose if args.policy == "ollama" else decide)
        report["policy"] = args.policy
        print(json.dumps(report, indent=2))
    finally:
        memory.db.close()


if __name__ == "__main__":
    main()
