"""Time complete Python audit and workbench batch operations on both revisions."""

import argparse
import cProfile
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time


def worker(case, count, profile):
    from acceptance_desk import audit, layout_differences
    from acceptance_desk.align import _alignment_rows
    from workbench.session import Session

    text = "访谈记录等待审核。\n\n" * count
    if case == "batch":
        report = audit("", text, mode="rules_only")
        session = Session()
        session.load("", text, report, title="Benchmark", names={}, formats={})
        ids = session.order
        assert len(ids) == count

        def operation():
            return (
                session.batch(ids, "accepted"),
                session.travel("undo"),
                session.travel("redo"),
            )

        def verify(result):
            changes, undo, redo = result
            assert changes == ids
            initial = undo["decisions"]
            assert list(initial) == ids
            assert session.undo[-1]["decisions"] == initial

            final = {row["id"]: row["decision"] for row in session.review["changes"]}
            assert final == redo["decisions"]
            for row in session.review["changes"]:
                decision = row["decision"]
                assert initial[row["id"]]["status"] == "pending"
                assert decision["status"] == "accepted"
                assert decision["final_text"] == row["revised"]["text"]
                assert decision["decided_by"] == "user" and decision["decided_at"]
            return changes, initial, {cid: {**decision, "decided_at": None}
                                      for cid, decision in final.items()}
    elif case == "layout":
        paragraphs = [f"{'``` ' if i % 11 == 0 else ''}第 {i} 段记录。"
                      for i in range(count)]
        original = "\n\n".join(paragraphs)
        revised = "\n\n\n".join(paragraphs)
        report = audit(original, revised, mode="rules_only")
        assert not report["changes"]

        def operation():
            return layout_differences(report, original, revised, markdown=True)

        def verify(result):
            assert len(result) == count - 1
            assert all(diff.markdown_risk for diff in result)
            return [asdict(diff) for diff in result]
    else:
        if case == "example":
            original, revised = [Path(f"examples/long_{side}.txt").read_text(encoding="utf-8")
                                 for side in ("original", "revised")]
        else:
            original, revised = text, text + "新增一段结论。"
        _alignment_rows.cache_clear()

        def operation():
            return audit(original, revised, mode="rules_only")

        def verify(report):
            report["run"].pop("created_at")
            if case == "append":
                assert report["document"]["original_paragraphs"] == count
                assert [row["alignment"] for row in report["changes"]] == ["0-1"]
            assert report["changes"]
            return report

    profiler = cProfile.Profile() if profile else None
    start = time.perf_counter()
    result = profiler.runcall(operation) if profiler else operation()
    elapsed = time.perf_counter() - start
    if profiler:
        profiler.print_stats(sort="cumulative")
    digest = hashlib.sha256(json.dumps(verify(result), sort_keys=True).encode()).hexdigest()
    print(json.dumps({"seconds": elapsed, "sha256": digest}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, help="Path to a checkout of the baseline")
    parser.add_argument("--case", required=True, choices=("append", "batch", "example", "layout"))
    parser.add_argument("--count", type=int, default=12000)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()
    if args.base is None:
        worker(args.case, args.count, args.profile)
        return

    current = Path(__file__).resolve().parents[1]
    samples = {"base": [], "current": []}
    digest = None
    for run in range(args.runs):
        versions = [("base", args.base.resolve()), ("current", current)]
        for label, path in versions[::1 if run % 2 == 0 else -1]:
            result = subprocess.check_output(
                [sys.executable, __file__, "--case", args.case, "--count", str(args.count)],
                cwd=path, env={**os.environ, "PYTHONPATH": str(path)}, text=True,
            )
            sample = json.loads(result)
            if digest is None:
                digest = sample["sha256"]
            assert sample["sha256"] == digest, "Outputs differ across versions"
            samples[label].append(sample["seconds"])
            print(label, sample, flush=True)
    old, new = (statistics.median(samples[label]) for label in ("base", "current"))
    print(json.dumps({"median_speedup": old / new, "seconds": samples}, indent=2))


if __name__ == "__main__":
    main()
