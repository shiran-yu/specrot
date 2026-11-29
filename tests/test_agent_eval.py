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
