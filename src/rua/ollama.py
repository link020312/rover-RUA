"""Local model proposes a tool. The simulator validates the request."""
import json
import urllib.request


def propose(event, state, views, home):
    choices = ["inspect", "visit", "remember", "return_home", "stop"]
    prompt = (
        "Find a red object, record its location and return home. Choose ONE tool. "
        "Use the latest event type, not the robot readiness flag. "
        "inspect: unverified candidate "
        "(red_candidate or visit_succeeded). visit: move to remaining viewpoint "
        "(candidate_rejected). remember: persist target_confirmed. "
        "return_home: go home after record_saved. stop: unsafe. "
        "A successful visit confirms arrival only. Any new candidate still needs "
        "inspection. Never remember without location and evidence.\n"
        + json.dumps(dict(observation=event, body=state, views=views, home=home))
        + "\nLatest event type: " + event["event"])
    body = dict(model="qwen3-vl:4b-instruct-q4_K_M", prompt=prompt, stream=False,
                format={"type": "object", "properties": {
                    "tool": {"type": "string", "enum": choices}},
                    "required": ["tool"], "additionalProperties": False},
                options=dict(temperature=0, num_ctx=2048, num_predict=40))
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with local.open(req, timeout=120) as response:
        result = json.loads(json.load(response)["response"])
    if not isinstance(result, dict) or list(result) != ["tool"] or result["tool"] not in choices:
        raise ValueError("invalid tool from model")
    tool = result["tool"]
    # Only use simulator-owned arguments, never arbitrary model-supplied values.
    targets = event.get("remaining_viewpoints") or views
    args = {"visit": {"viewpoint": targets[0]},
            "return_home": {"home_ref": home}, "stop": {"reason": "model_request"},
            "inspect": {"candidate": event.get("candidate")},
            "remember": {"candidate": event.get("candidate")}}
    return tool, args[tool]
