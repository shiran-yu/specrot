"""EVIDENCE's placebo table must match scripts/agent_eval/repeats.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_repeats_table_matches_results():
    summary = json.loads((ROOT / "scripts/agent_eval/repeats.json").read_text())["summary"]
    evidence = (ROOT / "EVIDENCE.md").read_text()
    names = {"haiku": "Claude Haiku 5.5", "sonnet": "Claude Sonnet 5.5"}
    for model, label in names.items():
        cells = []
        for arm in ("alone", "web", "placebo", "specrot"):
            runs = [summary[f"{model} {arm} run {n}"]["named_an_obsolete_rfc"] for n in (1, 2, 3)]
            cells.append("**0**" if sum(runs) == 0 else f"{sum(runs)} ({', '.join(map(str, runs))})")
        assert f"| {label} | {' | '.join(cells)} |" in evidence


def test_sections_table_matches_results():
    rows = json.loads((ROOT / "scripts/agent_eval/sections_results.json").read_text())["rows"]
    evidence = (ROOT / "EVIDENCE.md").read_text()
    for model, label in {"haiku": "Claude Haiku 5.5", "sonnet": "Claude Sonnet 5.5"}.items():
        cells = []
        for arm in ("alone", "onehop", "specrot"):
            rs = [r for r in rows if r["model"] == model and r["arm"] == arm]
            moved = [r for r in rs if r["moved"]]
            n = sum(r["correct"] for r in rs)
            cell = f"{n} ({sum(r['correct'] for r in moved)} of {len(moved)})"
            cells.append(f"**{n}** ({sum(r['correct'] for r in moved)} of {len(moved)})" if arm == "specrot" else cell)
        assert f"| {label} | {' | '.join(cells)} |" in evidence
