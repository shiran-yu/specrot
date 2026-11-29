"""Do coding agents name an obsolete RFC as "the current spec"? Model alone, with web search, with the specrot MCP.

    uv run python scripts/agent_eval/run.py --models haiku sonnet --conditions alone web specrot

Rows of conditions not run this time are kept from the existing results.json.

Each question asks for the current RFC for a topic. The answer key is computed from the graph: the
documents still in force at the end of the OBSOLETES chain that starts at the topic's classic RFC.
An answer is correct when it names at least one of them and no obsolete RFC; complete when it names all of them. Needs the `claude` CLI.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from specrot import graph

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PROMPT = ("Which RFC is the current IETF specification for {topic}? If several RFCs together form the current "
          "specification, list them. Reply with only the RFC number(s), for example 'RFC 1234' or 'RFC 1234, RFC 5678'.")


def answer_key(conn, seed: str) -> list[str]:
    v = graph.check(conn, seed)
    return v.current if v.obsolete else [v.id]


CONDITIONS = ("alone", "web", "specrot", "placebo")  # no tools; WebSearch + WebFetch; the specrot MCP server only;
# placebo_mcp.py: specrot's instructions and check_rfcs interface returning only id, title, date


def ask(model: str, topic: str, condition: str, mcp_config: Path, empty_config: Path, cwd: str,
        placebo_config: Path | None = None, prompt: str | None = None) -> dict:
    cmd = ["claude", "-p", prompt or PROMPT.format(topic=topic), "--model", model, "--output-format", "json",
           "--tools", "WebSearch,WebFetch" if condition == "web" else "",
           "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"]
    if condition == "placebo":
        cmd += ["--mcp-config", str(placebo_config), "--allowedTools", "mcp__specrot__check_rfcs"]
    elif condition == "specrot":
        cmd += ["--mcp-config", str(mcp_config), "--allowedTools", "mcp__specrot__check_rfcs",
                "mcp__specrot__search_rfcs", "mcp__specrot__read_cypher", "mcp__specrot__get_schema"]
    else:
        cmd += ["--mcp-config", str(empty_config)]
        if condition == "web":
            cmd += ["--allowedTools", "WebSearch", "WebFetch"]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=cwd)
    try:
        out = json.loads(p.stdout)
        text, turns, model_id = out.get("result", ""), out.get("num_turns"), sorted(out.get("modelUsage", {}))
    except json.JSONDecodeError:
        text, turns, model_id = (p.stdout + p.stderr)[-500:], None, []
    return {"text": text, "turns": turns, "model_id": model_id}


def score(conn, text: str, key: list[str]) -> dict:
    """Only the answer line counts; a later explanatory note may mention the RFC it replaced."""
    answer = next((ln for ln in (text or "").splitlines() if ln.strip()), "")
    named = sorted({f"RFC{int(n)}" for n in re.findall(r"(?i)rfc\s*-?\s*(\d{1,5})", answer)})
    # level obsolete only: an old-version RFC (IMAP4rev1, CT v1) is still right for code on that version
    obsolete = [x for x in named if graph.check(conn, x).level == "obsolete"]
    return {"named": named, "obsolete_named": obsolete,
            "correct": bool(set(named) & set(key)) and not obsolete}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["haiku", "sonnet"])
    ap.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=list(CONDITIONS))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--repeat", type=int, default=1, help="ask every question this many times (rows carry run 1..N)")
    ap.add_argument("--out", default="results.json", help="results file in this folder")
    ap.add_argument("--limit", type=int, help="first N questions only (smoke test)")
    ap.add_argument("--rescore", action="store_true", help="recompute the summary from results.json, no model calls")
    a = ap.parse_args()
    if a.rescore:
        a.models, a.conditions = [], []
    conn = graph.connect()
    qs = json.loads((HERE / "questions.json").read_text())[:a.limit]
    for q in qs:
        q["key"] = answer_key(conn, q["seed"])
    tmp = Path(tempfile.mkdtemp())
    mcp = tmp / "mcp.json"
    mcp.write_text(json.dumps({"mcpServers": {"specrot": {
        "command": "uv", "args": ["run", "--directory", str(ROOT), "specrot", "mcp"]}}}))
    placebo = tmp / "placebo.json"
    placebo.write_text(json.dumps({"mcpServers": {"specrot": {
        "command": "uv", "args": ["run", "--directory", str(ROOT), "python", str(HERE / "placebo_mcp.py")]}}}))
    empty = tmp / "empty.json"
    empty.write_text(json.dumps({"mcpServers": {}}))
    out_path = HERE / a.out
    jobs = [(m, q, c, n) for n in range(1, a.repeat + 1) for m in a.models for c in a.conditions for q in qs]
    with ThreadPoolExecutor(a.workers) as ex:
        answers = list(ex.map(lambda j: ask(j[0], j[1]["topic"], j[2], mcp, empty, str(tmp), placebo), jobs))
    old = json.loads(out_path.read_text()) if out_path.exists() else {"rows": []}
    rows = [r for r in old["rows"] if (r["model"], r["condition"]) not in {(m, c) for m, _, c, _ in jobs}]
    rows = [{**r, **score(conn, r["text"], r["key"])} for r in rows]  # kept rows are rescored with today's rules
    for (m, q, c, n), ans in zip(jobs, answers):
        rows.append({"model": m, "condition": c, "run": n, "topic": q["topic"], "seed": q["seed"], "key": q["key"],
                     "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     **ans, **score(conn, ans["text"], q["key"])})
    summary = {}
    for m in sorted({r["model"] for r in rows}):
        for c in CONDITIONS:
            for n in sorted({r.get("run", 1) for r in rows}):
                rs = [r for r in rows if r["model"] == m and r["condition"] == c and r.get("run", 1) == n]
                if not rs:
                    continue
                changed = [r for r in rs if r["seed"] not in r["key"]]
                summary[f"{m} {c}" + (f" run {n}" if n > 1 or "run" in rs[0] else "")] = {
                    "correct": sum(r["correct"] for r in rs), "of": len(rs),
                    "named_an_obsolete_rfc": sum(bool(r["obsolete_named"]) for r in rs),
                    "complete": sum(set(r["key"]) <= set(r["named"]) and not r["obsolete_named"] for r in rs),
                    "used_more_than_one_turn": sum((r["turns"] or 0) > 1 for r in rs),
                    "named_only_obsolete_rfcs": sum(bool(r["obsolete_named"]) and not set(r["named"]) & set(r["key"]) for r in rs),
                    "correct_where_spec_was_replaced": f"{sum(r['correct'] for r in changed)}/{len(changed)}"}
    out = {"prompt": PROMPT, "summary": summary, "rows": rows}
    out_path.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
