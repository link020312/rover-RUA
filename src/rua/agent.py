from .body_state import estimate


def decide(event, state, views, home):
    if not estimate(state).ready:
        return "stop", {"reason": event["event"]}
    kind = event["event"]
    if kind == "ready":
        return "observe", {"viewpoint": views[0]}
    if kind in ("red_candidate", "visit_succeeded"):
        return "inspect", {"candidate": event["candidate"]}
    if kind == "candidate_rejected" and event["remaining_viewpoints"]:
        return "visit", {"viewpoint": event["remaining_viewpoints"][0]}
    if kind == "target_confirmed":
        return "remember", {"candidate": event["candidate"]}
    if kind == "record_saved":
        return "return_home", {"home_ref": home}
    return None


def run(sim):
    def call(tool, **args):
        return sim.call(sim.task, str(len(sim.trace)+1),
                        sim.current["observation_id"], tool, **args)

    outcome = "budget_exhausted"
    for _ in range(12):
        state = call("get_state")["data"]
        action = decide(sim.current, state, sim.views, sim.home)
        if not action:
            outcome = "not_found" if sim.current["event"] == "candidate_rejected" else "incomplete"
            break
        tool, args = action
        reply = call(tool, **args)
        if tool == "stop":
            outcome = "stopped" if reply["status"] == "succeeded" else "needs_assistance"
            break
        if reply["status"] in ("failed", "rejected"):
            outcome = sim.current["event"] if reply["status"] == "failed" else "rejected"
            break
        if sim.arrived:
            outcome = "succeeded" if call("recall", target="red")["data"] else "incomplete"
            break
    return dict(run=sim.run, status=outcome, arrived=sim.arrived,
                records=sim.memory.recall(sim.run), trace=sim.trace)
