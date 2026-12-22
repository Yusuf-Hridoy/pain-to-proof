"""Turn the anonymous per-PR results into the numbers the site shows.

Nothing here knows a repo name. It reads only the anonymous raw files the
sample run wrote.
"""

from __future__ import annotations

import datetime
import json
from collections import Counter, defaultdict
from pathlib import Path

from tools.lab_common.summary_schema import (
    Bar,
    CaseSummary,
    DataTable,
    Headline,
    RunInfo,
    load_summary,
)
from tools.swap_check.decide_verdict import VERDICT_ORDER

CASE_ID = "01-green-checks-prove-nothing"
DEFAULT_OUT = Path("cases") / CASE_ID / "results" / "summary.json"
RUN_COMMAND = "GitHub Actions: Run Case 01 swap check"
HEADLINE_LABEL = "real AI bug fixes had tests that proved the fix"

# PROVEN first, then down to the worst.
BAR_ORDER = tuple(reversed(VERDICT_ORDER))


def _read_raw(raw_dir: Path) -> list[dict]:
    results = []
    for path in sorted(Path(raw_dir).glob("PR-*.json")):
        results.append(json.loads(path.read_text(encoding="utf-8")))
    return results


def build_case_01_summary(
    raw_dir: Path,
    run_date: datetime.date,
    settings: dict[str, str],
    out_path: Path | None = None,
) -> CaseSummary:
    """Build, write and check the Case 1 summary.json."""
    out_path = Path(out_path) if out_path else DEFAULT_OUT
    results = _read_raw(raw_dir)

    tried = [item for item in results if item.get("verdict")]
    could_not_run = [item for item in tried if item["verdict"] == "COULD NOT RUN"]
    ran = [item for item in tried if item["verdict"] != "COULD NOT RUN"]
    proven = [item for item in ran if item["verdict"] == "PROVEN"]

    counts = Counter(item["verdict"] for item in tried)

    by_agent: dict[str, list[dict]] = defaultdict(list)
    for item in ran:
        by_agent[item.get("agent") or "unknown"].append(item)

    is_live = len(ran) > 0

    summary = CaseSummary(
        case_id=CASE_ID,
        version="v1",
        status="live" if is_live else "in-progress",
        headline=Headline(
            value=f"{len(proven)} of {len(ran)}" if is_live else None,
            label=HEADLINE_LABEL if is_live else "Results coming soon",
        ),
        run=RunInfo(
            date=run_date,
            command=RUN_COMMAND,
            models=[],
            settings=dict(settings),
        ),
        bars=[
            Bar(label=verdict, value=float(counts[verdict]))
            for verdict in BAR_ORDER
            if counts[verdict]
        ],
        tables=[
            DataTable(
                title="How the sample was picked",
                columns=["Step", "PRs"],
                rows=[
                    ["Picked", len(results)],
                    ["Tried", len(tried)],
                    ["Ran", len(ran)],
                    ["Could not run", len(could_not_run)],
                ],
            ),
            DataTable(
                title="Verdicts by AI agent",
                columns=["Agent", "Ran", "Proven"],
                rows=[
                    [
                        agent,
                        len(items),
                        sum(1 for item in items if item["verdict"] == "PROVEN"),
                    ]
                    for agent, items in sorted(by_agent.items())
                ],
            ),
        ],
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        summary.model_dump_json(indent=2) + "\n", encoding="utf-8"
    )
    load_summary(out_path)
    return summary


def pull_request_body(summary: CaseSummary) -> str:
    """The text of the results pull request: counts only, no names."""
    lines = [
        "This pull request holds the Case 1 results from one run of the swap check.",
        "",
        "Headline: "
        + (summary.headline.value or "nothing ran")
        + " "
        + summary.headline.label,
        "",
        "How the sample was picked:",
        "",
        "| Step | PRs |",
        "| --- | --- |",
    ]
    for step, count in summary.tables[0].rows:
        lines.append(f"| {step} | {count} |")

    lines += ["", "Verdicts:", "", "| Verdict | PRs |", "| --- | --- |"]
    for bar in summary.bars:
        lines.append(f"| {bar.label} | {int(bar.value)} |")

    lines += [
        "",
        "Every result is anonymous: no repo name, owner, pull request number,",
        "file path or test name is stored.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        prog="python -m tools.swap_check.build_case_01_summary",
        description="Build the Case 1 summary.json from the anonymous results.",
    )
    parser.add_argument("--raw-dir", required=True)
    parser.add_argument("--out", default=None)
    parser.add_argument("--pr-body", default=None)
    parser.add_argument("--run-date", default=None, help="YYYY-MM-DD, today if absent")
    parser.add_argument("--dataset-revision", default="")
    parser.add_argument("--candidates", default="")
    parser.add_argument("--max-ran", default="")
    parser.add_argument("--timeout-minutes", default="")

    try:
        args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit:
        return 2

    run_date = (
        datetime.date.fromisoformat(args.run_date)
        if args.run_date
        else datetime.date.today()
    )
    settings = {
        "dataset_revision": args.dataset_revision,
        "candidates": args.candidates,
        "max_ran": args.max_ran,
        "timeout_minutes": args.timeout_minutes,
    }
    out_path = Path(args.out) if args.out else DEFAULT_OUT
    summary = build_case_01_summary(Path(args.raw_dir), run_date, settings, out_path)
    print(f"Wrote {out_path}")

    if args.pr_body:
        Path(args.pr_body).write_text(pull_request_body(summary), encoding="utf-8")
        print(f"Wrote {args.pr_body}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
