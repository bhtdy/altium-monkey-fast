"""Render each PcbDoc with the altium_monkey found on PYTHONPATH and report timings + a hash of the SVG.

Run it once per source tree (baseline and fast) and compare with bench/compare.py:

    python bench/run_bench.py --out bench/out/fast  file1.PcbDoc file2.PcbDoc ...

Environment: PYTHONPATH must point at the `src/py` folder under test (the editable install of this repo is the default).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--out", required=True, help="directory for <name>.svg and results.json")
    parser.add_argument("--repeat", type=int, default=1, help="render each file N times in-process (reports the best and the first)")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    t = time.perf_counter()
    import altium_monkey
    from altium_monkey import AltiumPcbDoc

    results = {"import_s": round(time.perf_counter() - t, 3), "source": str(Path(altium_monkey.__file__).parent), "files": {}}
    for name in args.files:
        path = Path(name)
        t = time.perf_counter()
        doc = AltiumPcbDoc.from_file(str(path))
        parse = time.perf_counter() - t
        times = []
        svg = ""
        for _ in range(args.repeat):
            t = time.perf_counter()
            svg = doc.to_svg()
            times.append(time.perf_counter() - t)
        (out / (path.stem + ".svg")).write_text(svg, encoding="utf-8")
        results["files"][path.name] = {
            "parse_s": round(parse, 3),
            "render_first_s": round(times[0], 3),
            "render_best_s": round(min(times), 3),
            "svg_bytes": len(svg),
            "svg_md5": hashlib.md5(svg.encode("utf-8")).hexdigest(),
            "primitives": {k: len(getattr(doc, k, [])) for k in ("tracks", "arcs", "vias", "pads", "fills", "regions", "texts")},
        }
    (out / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
