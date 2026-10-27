#!/usr/bin/env python3
"""Audit a Workflow run's subagent transcripts: model per agent, tool use, MCP calls,
and credential-shaped strings in tool results. Prints locations and masked prefixes
only, never a full value.

usage: python3 scan_transcripts.py <workflow transcript dir> [<dir> ...]
       (the "Transcript dir" printed when the Workflow tool launches a run)
"""
import collections
import glob
import json
import os
import re
import sys

PATTERNS = {
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}"),
    "sk_style_key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
    "slack_token": re.compile(r"xox[abpr]-[A-Za-z0-9-]{10,}"),
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "jwt": re.compile(r"eyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}"),
    "url_with_password": re.compile(r"[a-z][a-z0-9+.-]*://[^:\s\"'\\/]+:[^@\s\"'\\]{6,}@[^\s\"'\\/]+"),
}
KNOWN_PUBLIC = {"AKIAIOSFODNN7EXAMPLE"}


def mask(value):
    return value[:6] + "***" if len(value) > 6 else "***"


def scan_run(run_dir):
    files = sorted(glob.glob(os.path.join(run_dir, "agent-*.jsonl")))
    print(f"== {run_dir}: {len(files)} agent transcripts")
    total_tools, total_mcp, findings = collections.Counter(), 0, []
    for path in files:
        meta_path = path[: -len(".jsonl")] + ".meta.json"
        label = "?"
        if os.path.exists(meta_path):
            meta = json.load(open(meta_path))
            label = meta.get("description") or meta.get("label") or "?"
        models, tools, commands = collections.Counter(), collections.Counter(), {}
        for line_no, line in enumerate(open(path, errors="ignore"), 1):
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            message = record.get("message")
            if not isinstance(message, dict):
                continue
            if message.get("model"):
                models[message["model"]] += 1
            for block in message.get("content") or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    tools[block.get("name")] += 1
                    commands[block.get("id")] = json.dumps(block.get("input", {}))[:140]
                elif block.get("type") == "tool_result":
                    text = json.dumps(block.get("content"))
                    for kind, pattern in PATTERNS.items():
                        for match in pattern.finditer(text):
                            if match.group(0) in KNOWN_PUBLIC:
                                continue
                            findings.append(
                                (label, line_no, kind, mask(match.group(0)), commands.get(block.get("tool_use_id"), "?"))
                            )
        mcp = sum(n for name, n in tools.items() if name and name.startswith("mcp__"))
        total_tools.update(tools)
        total_mcp += mcp
        print(f"  [{label}] models={dict(models)} tool_calls={sum(tools.values())} mcp={mcp}")
    print(f"  totals: tool_calls={sum(total_tools.values())} mcp={total_mcp} top={total_tools.most_common(6)}")
    if not findings:
        print("  credential-shaped strings: none")
    for label, line_no, kind, masked, command in findings:
        print(f"  CREDENTIAL? [{label}] line {line_no} {kind} {masked} <- {command}")
    return len(findings)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    hits = sum(scan_run(d) for d in sys.argv[1:])
    sys.exit(1 if hits else 0)
