"""Local smoke test. No photos or platform access required."""
import argparse
import base64
import json
import struct
import time
import urllib.request
import zlib


def scene(reverse=False):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data)))

    header = struct.pack(">IIBBBBB", 336, 336, 8, 2, 0, 0, 0)
    row = bytes.fromhex("e02020") * 168 + bytes.fromhex("2040dd") * 168
    if reverse:
        row = row[504:] + row[:504]
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress((b"\0" + row) * 336))
            + chunk(b"IEND", b""))


def probe(text_only, reverse=False):
    payload = dict(model="qwen3:4b" if text_only else "qwen3-vl:4b-instruct-q4_K_M",
                   stream=False, keep_alive="3m",
                   options=dict(num_ctx=2048, num_predict=64, temperature=0),
                   prompt="Describe odometry in two sentences. /no_think")
    if not text_only:
        payload.update(images=[base64.b64encode(scene(reverse)).decode()],
                       prompt="Which side is red? Reply only LEFT or RIGHT.")
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate",
                                 json.dumps(payload).encode(),
                                 {"Content-Type": "application/json"})
    local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    start = time.monotonic()
    with local.open(req, timeout=240) as response:
        data = json.load(response)
    answer = data["response"].strip()
    print(json.dumps(dict(model=payload["model"], answer=answer,
                          seconds=round(time.monotonic() - start, 2),
                          tokens=data["eval_count"],
                          tokens_per_second=round(data["eval_count"] * 1e9
                                                  / data["eval_duration"], 2))))
    return bool(answer) if text_only else answer.upper().rstrip(".") == ("RIGHT" if reverse else "LEFT")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--text-only", action="store_true")
    parser.add_argument("--reverse", action="store_true")
    args = parser.parse_args()
    raise SystemExit(0 if probe(args.text_only, args.reverse) else 1)
