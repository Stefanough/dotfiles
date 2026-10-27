#!/usr/bin/env python3
"""Tool-less fan-out: send prepared items to a model behind an Anthropic-compatible proxy
and collect JSON answers. The model gets only the text you put in each item: no tools,
no filesystem, no MCP. Stdlib only.

usage: python3 fanout.py --items items.jsonl --system system.md --out results.jsonl
                         [--model deepseek-v4.1-flash] [--concurrency 8] [--max-tokens 4000]

items.jsonl: one JSON object per line, {"id": "...", "prompt": "..."}. Redact before writing it.
Each prompt must ask for a single JSON object. A line in results.jsonl is
{"id", "ok", "json" | "error", "model", "usage"}. Re-running skips ids already ok in --out.
The answering model is recorded per item; confirm it in the proxy's logs too.
Environment: ANTHROPIC_BASE_URL (proxy root); auth from ANTHROPIC_AUTH_TOKEN or
ANTHROPIC_API_KEY, plus ANTHROPIC_CUSTOM_HEADERS ("Name: value" lines) when the proxy uses them.
"""
import argparse
import concurrent.futures
import http.client
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request


def headers():
    result = {"content-type": "application/json", "anthropic-version": "2023-06-01"}
    token = os.environ.get("ANTHROPIC_AUTH_TOKEN") or os.environ.get("ANTHROPIC_API_KEY")
    if token:
        result["x-api-key"] = token
        result["authorization"] = f"Bearer {token}"
    for line in os.environ.get("ANTHROPIC_CUSTOM_HEADERS", "").splitlines():
        if ":" in line:
            name, value = line.split(":", 1)
            result[name.strip()] = value.strip()
    return result


def extract_json(text):
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    candidate = fenced.group(1) if fenced else text[text.find("{") : text.rfind("}") + 1]
    return json.loads(candidate)


RETRYABLE_STATUS = {408, 409, 429}


def failure(item, message):
    return {"id": item["id"], "ok": False, "error": message[:500]}


def call(url, model, system, item, max_tokens, attempts=4):
    body = json.dumps(
        {"model": model, "max_tokens": max_tokens, "temperature": 0, "system": system,
         "messages": [{"role": "user", "content": item["prompt"]}]}
    ).encode()
    for attempt in range(attempts):
        last = attempt == attempts - 1
        try:
            request = urllib.request.Request(url, data=body, headers=headers(), method="POST")
            with urllib.request.urlopen(request, timeout=180) as response:
                payload = json.load(response)
            if payload.get("stop_reason") == "max_tokens":
                return failure(item, "truncated at max_tokens: raise --max-tokens or shrink the item")
            text = "".join(block.get("text", "") for block in payload.get("content", []) if block.get("type") == "text")
            return {"id": item["id"], "ok": True, "json": extract_json(text),
                    "model": payload.get("model"), "usage": payload.get("usage")}
        except urllib.error.HTTPError as error:
            if last or (error.code < 500 and error.code not in RETRYABLE_STATUS):
                detail = error.read()[:300].decode(errors="replace")
                return failure(item, f"HTTP {error.code}: {detail}")
        except (OSError, http.client.HTTPException, ValueError) as error:
            if last:
                return failure(item, f"{type(error).__name__}: {error}")
        time.sleep(2 ** attempt + random.random())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--items", required=True)
    parser.add_argument("--system", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--model", default="deepseek-v4.1-flash")
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--max-tokens", type=int, default=4000)
    args = parser.parse_args()

    base = os.environ.get("ANTHROPIC_BASE_URL")
    if not base:
        sys.exit("ANTHROPIC_BASE_URL is not set")
    url = base.rstrip("/") + "/v1/messages"
    system = open(args.system).read()
    items = [json.loads(line) for line in open(args.items) if line.strip()]
    done = set()
    if os.path.exists(args.out):
        done = {row["id"] for row in map(json.loads, open(args.out)) if row.get("ok")}
    pending = [item for item in items if item["id"] not in done]
    print(f"{len(items)} items, {len(done)} already ok, {len(pending)} to run", file=sys.stderr)

    failures = 0
    with open(args.out, "a") as out, concurrent.futures.ThreadPoolExecutor(args.concurrency) as pool:
        for result in pool.map(lambda item: call(url, args.model, system, item, args.max_tokens), pending):
            out.write(json.dumps(result) + "\n")
            out.flush()
            failures += not result["ok"]
    models = {row.get("model") for row in map(json.loads, open(args.out)) if row.get("ok")}
    print(f"done: {len(pending) - failures} ok, {failures} failed; answering models: {sorted(m for m in models if m)}", file=sys.stderr)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
