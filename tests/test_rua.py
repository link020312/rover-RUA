import json
import tempfile
import unittest
from pathlib import Path

from rua.agent import decide, run
from rua.body_state import estimate
from rua.executor import Simulator
from rua.memory import Memory

TASK = json.loads(Path("examples/find-red-object.json").read_text(encoding="utf8"))


class Offline(unittest.TestCase):
    def test_policy_failure(self):
        def unavailable(*args):
            raise TimeoutError()
        report = run(Simulator(TASK, self.mem), unavailable)
        self.assertEqual(report["status"], "policy_error")
        self.assertEqual([s["request"]["tool"] for s in report["trace"]],
                         ["get_state", "observe", "get_state"])

    def test_stop_bypasses_policy(self):
        def checked(event, state, views, home):
            self.assertTrue(estimate(state).ready)
            return decide(event, state, views, home)
        report = run(Simulator(TASK, self.mem, "blocked"), checked)
        self.assertEqual(report["status"], "stopped")

    def setUp(self):
        self.mem = Memory(":memory:")
        self.addCleanup(self.mem.db.close)

    def test_fixture(self):
        report = run(Simulator(TASK, self.mem))
        steps = [s for s in report["trace"] if s["request"]["tool"] not in ("get_state", "recall")]
        self.assertEqual(len(steps), len(TASK["events"]))
        for i, original in enumerate(TASK["events"]):
            expected = original.copy()
            tool = expected.pop("expected_tool", None)
            if tool:
                self.assertEqual(steps[i+1]["request"]["tool"], tool)
            else:
                self.assertEqual(report["status"], expected.pop("expected_status"))
            self.assertEqual(steps[i]["receipt"]["data"], expected)
        self.assertEqual([x["candidate"] for x in report["records"]], ["c2"])

    def test_interruption(self):
        alt = TASK["alternative_event_after_o2"]
        for case in ("blocked", "stale", "lost", "stop_timeout"):
            sim = Simulator(TASK, self.mem, case)
            report = run(sim)
            self.assertEqual(report["status"], "needs_assistance" if case == "stop_timeout" else "stopped")
            self.assertEqual(sim.trace[-1]["request"]["tool"], alt["expected_tool"])
            self.assertEqual(bool(sim.pending), case == "stop_timeout")
            for tool in alt["forbidden_tools"]:
                self.assertEqual(sim.call(sim.task, tool, sim.current["observation_id"], tool)["status"],
                                 "rejected")

    def test_not_found(self):
        report = run(Simulator(TASK, self.mem, "not_found"))
        self.assertEqual(report["status"], "not_found")
        self.assertFalse(report["records"])

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "test.db"
            memory = Memory(db)
            report = run(Simulator(TASK, memory, "return_failed"))
            memory.db.close()
            self.assertEqual(report["status"], "return_failed")
            other = Memory(db)
            try:
                self.assertEqual(other.recall(report["run"])[0]["candidate"], "c2")
                self.assertFalse(run(Simulator(TASK, other, "not_found"))["records"])
            finally:
                other.db.close()

    def test_requests(self):
        sim = Simulator(TASK, self.mem)
        def observe():
            return sim.call(sim.task, "one", "start", "observe", viewpoint="A")
        self.assertEqual(observe(), observe())
        self.assertEqual(len(sim.trace), 1)
        for args in [(sim.task, "one", "start", "stop"), ("foreign", "two", "o1", "stop"),
                     (sim.task, "two", "start", "observe"), (sim.task, "two", "o1", "shell")]:
            with self.assertRaises(ValueError):
                sim.call(*args)
        sim.call(sim.task, "inspect", "o1", "inspect", candidate="c1")
        self.assertEqual(sim.call(sim.task, "visit", "o2", "visit", viewpoint="C")["status"],
                         "rejected")

    def test_missing_evidence(self):
        self.assertFalse(estimate({}).ready)
        for key in ("location", "evidence", "time_s", "candidate"):
            event = TASK["events"][3].copy()
            del event[key]
            with self.assertRaises(ValueError):
                self.mem.save("run", event)
