"""Section lineage: where does a cited section of an obsolete RFC live now? The RFC index has no sections.

    uv run python scripts/agent_eval/sections.py --draw            # writes sections_questions.json
    uv run python scripts/agent_eval/sections.py --repeat 3        # writes sections_results.json

Questions: cited sections of obsolete RFCs in the 26 scanned projects that have a home in a document in
force (CONTINUES_AS), 40 drawn by a seeded hash. Arms: no tools; onehop, a placebo whose check_rfcs
returns id, title, date and the index's one-hop obsoleted_by (no sections); specrot. An answer is correct
when its first line names an RFC and section from the key (every current home of the section).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from specrot import graph

from run import ROOT, ask

HERE = Path(__file__).resolve().parent
QUESTIONS = HERE / "sections_questions.json"
PROMPT = ("Source code cites RFC {rfc} section {section} (\"{title}\"). Which RFC and section is the current IETF "
          "specification of that text? Reply with only the RFC and section, for example 'RFC 1234 §5.6'.")
ARMS = ("alone", "onehop", "specrot")
N = 40

CITED = """
MATCH (:File)-[c:CITES]->(r:RFC) WHERE r.obsolete AND NOT r.oldVersion AND size(c.sections) > 0
UNWIND c.sections AS s
RETURN DISTINCT r.id AS rfc, s AS section
"""


def draw(conn) -> list[dict]:
    qs = []
    for row in conn.execute(CITED):
        homes = graph.section_now(conn, row["rfc"], row["section"])
        if not homes:
            continue
        was = homes[0]["was"]
        key = sorted({f"{h['rfc']}#{h['section']}" for h in homes})
        qs.append({"rfc": row["rfc"], "section": row["section"], "title": was, "key": key,
                   "moved": all(k.split("#")[1] != row["section"] for k in key)})
    qs.sort(key=lambda q: hashlib.sha256(f"{q['rfc']}#{q['section']}".encode()).hexdigest())
    return qs[:N]


def rekey(conn, qs: list[dict]) -> list[dict]:
    """Recompute each question's key from the current graph and rewrite the questions file."""
    for q in qs:
        q["key"] = sorted({f"{h['rfc']}#{h['section']}" for h in graph.section_now(conn, q["rfc"], q["section"])})
        q["moved"] = all(k.split("#")[1] != q["section"] for k in q["key"])
    QUESTIONS.write_text(json.dumps(qs, indent=1) + "\n")
    return qs


def score(text: str, key: list[str]) -> dict:
    answer = next((ln for ln in (text or "").splitlines() if ln.strip()), "")
    named = sorted({f"RFC{int(r)}#{s.rstrip('.')}" for r, s in
                    re.findall(r"(?i)rfc\s*-?\s*(\d{1,5})[^\d§]{0,12}?(?:§|section|sec\.?)\s*((?:[A-Z]|\d+)(?:\.\d+)*)", answer)})
    return {"named": named, "correct": bool(set(named) & set(key)),
            "right_rfc": bool({n.split("#")[0] for n in named} & {k.split("#")[0] for k in key})}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draw", action="store_true")
    ap.add_argument("--models", nargs="+", default=["haiku", "sonnet"])
    ap.add_argument("--arms", nargs="+", choices=ARMS, default=list(ARMS))
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="sections_results.json")
    ap.add_argument("--rescore", action="store_true", help="re-key from the current graph and rescore the --out file, no model calls")
    a = ap.parse_args()
    conn = graph.connect()
    if a.draw:
        qs = draw(conn)
        QUESTIONS.write_text(json.dumps(qs, indent=1) + "\n")
        print(len(qs), "questions,", sum(q["moved"] for q in qs), "with a new section number")
        return
    if a.rescore:
        rows = json.loads((HERE / a.out).read_text())["rows"]
        keys = {(q["rfc"], q["section"]): q for q in rekey(conn, json.loads(QUESTIONS.read_text()))}
        rows = [{**r, "key": keys[(r["rfc"], r["section"])]["key"], "moved": keys[(r["rfc"], r["section"])]["moved"]}
                for r in rows]
        rows = [{**r, **score(r["text"], r["key"])} for r in rows]
        a.models, a.arms = sorted({r["model"] for r in rows}), [x for x in ARMS if any(r["arm"] == x for r in rows)]
        a.repeat = max(r["run"] for r in rows)
        return write(a, rows)
    qs = json.loads(QUESTIONS.read_text())[:a.limit]
    tmp = Path(tempfile.mkdtemp())
    mcp = tmp / "mcp.json"
    mcp.write_text(json.dumps({"mcpServers": {"specrot": {
        "command": "uv", "args": ["run", "--directory", str(ROOT), "specrot", "mcp"]}}}))
    onehop = tmp / "onehop.json"
    onehop.write_text(json.dumps({"mcpServers": {"specrot": {
        "command": "uv", "args": ["run", "--directory", str(ROOT), "python", str(HERE / "placebo_mcp.py")],
        "env": {"PLACEBO_ONEHOP": "1"}}}}))
    empty = tmp / "empty.json"
    empty.write_text(json.dumps({"mcpServers": {}}))
    condition = {"alone": "alone", "onehop": "placebo", "specrot": "specrot"}
    jobs = [(m, q, arm, n) for n in range(1, a.repeat + 1) for m in a.models for arm in a.arms for q in qs]

    def run(j):
        m, q, arm, _ = j
        return ask(m, "", condition[arm], mcp, empty, str(tmp), onehop,
                   PROMPT.format(rfc=q["rfc"][3:], section=q["section"], title=q["title"]))
    with ThreadPoolExecutor(a.workers) as ex:
        answers = list(ex.map(run, jobs))
    rows = [{"model": m, "arm": arm, "run": n, **q, "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             **ans, **score(ans["text"], q["key"])} for (m, q, arm, n), ans in zip(jobs, answers)]
    write(a, rows)


def write(a, rows):
    summary = {}
    for m in a.models:
        for arm in a.arms:
            for n in range(1, a.repeat + 1):
                rs = [r for r in rows if (r["model"], r["arm"], r["run"]) == (m, arm, n)]
                summary[f"{m} {arm} run {n}"] = {
                    "correct": sum(r["correct"] for r in rs), "of": len(rs),
                    "correct_where_moved": f"{sum(r['correct'] for r in rs if r['moved'])}/{sum(r['moved'] for r in rs)}",
                    "right_rfc": sum(r["right_rfc"] for r in rs),
                    "used_more_than_one_turn": sum((r["turns"] or 0) > 1 for r in rs)}
    (HERE / a.out).write_text(json.dumps({"prompt": PROMPT, "summary": summary, "rows": rows}, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
