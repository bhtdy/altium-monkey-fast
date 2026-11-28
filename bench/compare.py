"""Run run_bench.py against the baseline release and the working tree, then compare timings and SVG output.

    python bench/compare.py [--files a.PcbDoc b.PcbDoc ...]

Files default to the PCBs in bench/corpus (see bench/make_corpus.ps1) plus the repository's example assets.
The baseline is the git worktree ../altium-monkey-baseline (tag v2026.9.22).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT.parent / "altium-monkey-baseline" / "src" / "py"
FAST = ROOT / "src" / "py"


def run(label: str, src: Path, files: list[str], repeat: int) -> dict:
    out = ROOT / "bench" / "out" / label
    env = dict(os.environ, PYTHONPATH=str(src))
    proc = subprocess.run(
        [sys.executable, str(ROOT / "bench" / "run_bench.py"), "--out", str(out), "--repeat", str(repeat), *files],
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print(proc.stdout, proc.stderr)
        raise SystemExit(f"{label} run failed")
    return json.loads((out / "results.json").read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--files", nargs="*")
    parser.add_argument("--repeat", type=int, default=2)
    args = parser.parse_args()

    files = args.files or [str(p) for p in sorted((ROOT / "bench" / "corpus").glob("*.PcbDoc"))]
    files += [str(p) for p in sorted((ROOT / "examples" / "assets" / "pcbdoc").glob("*.PcbDoc"))] if not args.files else []
    if not files:
        raise SystemExit("no PcbDoc files found")

    base = run("baseline", BASELINE, files, args.repeat)
    fast = run("fast", FAST, files, args.repeat)

    print(f"import: baseline {base['import_s']}s  fast {fast['import_s']}s")
    print(f"{'file':34s} {'baseline':>9s} {'fast':>8s} {'speedup':>8s}  output")
    bad = 0
    for name, b in base["files"].items():
        f = fast["files"][name]
        same = b["svg_md5"] == f["svg_md5"]
        bad += not same
        speedup = b["render_best_s"] / f["render_best_s"] if f["render_best_s"] else 0
        print(f"{name:34s} {b['render_best_s']:8.2f}s {f['render_best_s']:7.2f}s {speedup:7.1f}x  {'identical' if same else 'DIFFERENT'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
