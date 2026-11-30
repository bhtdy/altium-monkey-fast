# altium-monkey-fast

A performance-focused fork of [altium-monkey](https://github.com/wavenumber-eng/altium_monkey) (tag `v2026.9.22`), used by the
[altium-visual-diff](https://github.com/bhtdy/altium-visual-diff). Licensed **AGPL-3.0-or-later** like upstream (see `LICENSE`); anything built on it must be too.

Rule for this fork: **every optimization must leave the rendered SVG byte-identical** to upstream on the benchmark corpus.

## Benchmark

```powershell
bench\make_corpus.ps1          # extracts real PcbDocs from local repos into bench\corpus (git-ignored, private designs)
python bench\compare.py        # renders corpus + examples/assets with upstream and this tree, compares timing and SVG md5
```

`compare.py` needs the baseline as a git worktree next to this folder: `git worktree add ..\altium-monkey-baseline v2026.9.22`.

## Results (PCB to SVG, best of 2, 8 real boards, output identical)

| Board | Upstream | Fork | |
|---|---|---|---|
| PMU (4.6k tracks, 22k SVG elements) | 3.65 s | 0.64 s | 5.7x |
| PCM Main | 3.12 s | 0.56 s | 5.6x |
| PCM Aux | 2.00 s | 0.24 s | 8.3x |
| xIM Main | 2.09 s | 0.40 s | 5.2x |

## What was slow and what changed

* The renderer offers **every primitive to every layer** (`O(layers x primitives)`): PMU's 4,594 tracks became 92,264 `to_svg`
  calls, almost all of which return `[]` after a layer test. Tracks, arcs, texts, fills and regions are now grouped by layer once
  per render (`_prefilter_for_layer`); pads, vias and polygons decide per layer inside `to_svg` and are untouched.
* `inspect.signature` is cached per function (it took about 40 % of the time when called for each of those calls).
* `PcbLayerRef.from_legacy` / `from_v7_saved_layer_id` build a frozen object per call; they are memoized.
* The resolved layer stack was rebuilt 5x per render, and the component-linked text list once per layer; both are cached for the
  duration of one public `render_*` call (`_render_scope`), so editing a document between renders is still safe.
