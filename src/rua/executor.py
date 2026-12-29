from dataclasses import asdict
from uuid import uuid4

from .body_state import estimate

TOOLS = {"observe", "get_state", "recall", "inspect", "visit", "remember",
         "return_home", "stop"}


class Simulator:
    def __init__(self, task, memory, scenario="normal"):
        self.task = task["task_id"]
        self.run = self.task + "/" + uuid4().hex
        self.home = task["home_ref"]
        self.views = tuple(task["allowed_viewpoints"])
        self.memory = memory
        self.scenario = scenario
        self.signals = dict(fresh=True, localized=True, blocked=False)
        self.current = {"observation_id": "start", "event": "ready"}
        self.pending = None
        self.cache = {}
        self.trace = []
        self.arrived = False
        self.stopping = False

    @property
    def body(self):
        return estimate(self.signals)

    def call(self, task_id, request_id, observation_id, tool, **args):
        request = dict(task_id=task_id, request_id=request_id,
                       observation_id=observation_id, tool=tool, args=args)
        if request_id in self.cache:
            old, result = self.cache[request_id]
            if old != request:
                raise ValueError("request ID reused with different content")
            return result
        if (task_id != self.task or not request_id or tool not in TOOLS
                or observation_id != self.current["observation_id"]):
            raise ValueError("invalid or stale request")
        status, data = self.execute(tool, args)
        result = dict(request_id=request_id, status=status, data=data)
        self.cache[request_id] = request, result
        self.trace.append(dict(request=request, receipt=result))
        return result

    def execute(self, tool, args):
        event = self.current
        kind = event["event"]
        if tool == "get_state" and not args:
            return "succeeded", dict(**asdict(self.body), moving=self.pending is not None)
        if tool == "recall" and args == {"target": "red"}:
            return "succeeded", self.memory.recall(self.run)
        if tool == "stop" and set(args) == {"reason"} and args["reason"]:
            self.stopping = True
            if self.scenario == "stop_timeout":
                return "running", {}
            self.pending = None
            return self.emit("stop", "stop_confirmed")
        if self.pending or self.stopping or not self.body.ready:
            return "rejected", {}
        if tool == "observe" and kind == "ready" and args == {"viewpoint": self.views[0]}:
            return self.emit("o1", "red_candidate", candidate="c1")
        if (tool == "inspect" and kind in ("red_candidate", "visit_succeeded")
                and args == {"candidate": event["candidate"]}):
            if event["candidate"] == "c1":
                return self.emit("o2", "candidate_rejected",
                                 remaining_viewpoints=list(self.views[1:]), state="ready")
            if self.scenario == "not_found":
                return self.emit("o4", "candidate_rejected", remaining_viewpoints=[])
            return self.emit("o4", "target_confirmed", candidate="c2", time_s=18,
                             location={"frame": "mock_room", "xy_m": [1.3, 0.6]},
                             evidence=["o3", "o4"])
        if (tool == "visit" and kind == "candidate_rejected" and set(args) == {"viewpoint"}
                and args["viewpoint"] in self.views
                and args["viewpoint"] in event["remaining_viewpoints"]):
            if self.scenario in ("blocked", "stop_timeout", "stale", "lost"):
                self.pending = "visit"
                self.signals.update(fresh=self.scenario != "stale",
                                    localized=self.scenario != "lost",
                                    blocked=self.scenario in ("blocked", "stop_timeout"))
                reason = {"stale": "feedback_expired", "lost": "localization_lost"}
                return self.emit("o3b", reason.get(self.scenario, "blocked_while_moving"),
                                 status="running")
            return self.emit("o3", "visit_succeeded", **args, candidate="c2")
        if (tool == "remember" and kind == "target_confirmed"
                and args == {"candidate": event["candidate"]}):
            record = self.memory.save(self.run, event)
            return self.emit("o5", "record_saved", record_id=record, state="ready")
        if (tool == "return_home" and kind == "record_saved"
                and args == {"home_ref": self.home}):
            if self.scenario == "return_failed":
                return self.emit("o6", "return_failed", status="failed")
            self.arrived = True
            return self.emit("o6", "home_arrival_confirmed")
        return "rejected", {}

    def emit(self, oid, event, status="succeeded", **fields):
        self.current = dict(observation_id=oid, event=event, **fields)
        return status, self.current
