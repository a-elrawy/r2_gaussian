#!/usr/bin/env python3
"""
Summarize timing.yml files into a compact CSV + MD table.
Useful for reporting wall-clock time to reach 10k/30k at different view counts (RTX3090 runs).
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path
from typing import Any

import yaml


def _safe_get(d: dict[str, Any], *keys: str) -> Any:
    cur: Any = d
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur


def _detect_dataset(source_path: str | None) -> str | None:
    if not source_path:
        return None
    if "/synthetic_dataset/" in source_path:
        return "synthetic_dataset"
    if "/real_dataset/" in source_path:
        return "real_dataset"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-root", required=True, help="Root containing <variant>_<view>v_<iters>/<scene>/timing.yml")
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--out-md", required=True)
    ap.add_argument("--iters", type=int, default=30000)
    args = ap.parse_args()

    root = Path(args.model_root).resolve()
    tfiles = sorted(root.rglob("timing.yml"))
    rows: list[dict[str, Any]] = []
    pat = re.compile(r"^(?P<variant>.+)_(?P<view>[0-9]+)v_(?P<iters>[0-9]+)$")

    for tf in tfiles:
        model_dir = tf.parent
        parent = model_dir.parent.name
        m = pat.match(parent)
        if not m:
            continue
        iters = int(m.group("iters"))
        if iters != int(args.iters):
            continue
        variant = m.group("variant")
        view = int(m.group("view"))
        scene = model_dir.name
        # detect dataset from cfg_args.yml if present
        dataset = None
        try:
            cfg = yaml.safe_load((model_dir / "cfg_args.yml").read_text()) or {}
            if isinstance(cfg, dict):
                dataset = _detect_dataset(str(cfg.get("source_path")))
        except Exception:
            dataset = None
        d = yaml.safe_load(tf.read_text()) or {}
        ms = d.get("milestones", {}) if isinstance(d, dict) else {}
        r = {
            "variant": variant,
            "dataset": dataset,
            "view": view,
            "scene": scene,
            "model_dir": str(model_dir),
            "t_10k_min": _safe_get(ms, "iter_010000", "wall_time_min"),
            "t_30k_min": _safe_get(ms, "iter_030000", "wall_time_min"),
            "peak_alloc_mb_30k": _safe_get(ms, "iter_030000", "max_memory_allocated_mb"),
            "peak_reserved_mb_30k": _safe_get(ms, "iter_030000", "max_memory_reserved_mb"),
        }
        rows.append(r)

    out_csv = Path(args.out_csv).resolve()
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    cols = list(rows[0].keys()) if rows else [
        "variant","dataset","view","scene","model_dir","t_10k_min","t_30k_min","peak_alloc_mb_30k","peak_reserved_mb_30k"
    ]
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    def _to_f(x: Any) -> float | None:
        try:
            return float(x)
        except Exception:
            return None

    # MD: aggregated means by (dataset, view, variant) + per-run rows
    by_key: dict[tuple[str | None, int, str], list[dict[str, Any]]] = {}
    for r in rows:
        by_key.setdefault((r.get("dataset"), int(r["view"]), str(r["variant"])), []).append(r)

    lines: list[str] = []
    lines.append("## Timing summary (from timing.yml)")
    lines.append("")
    lines.append(f"- **model_root**: `{root}`")
    lines.append(f"- **iters**: {args.iters}")
    lines.append(f"- **runs_found**: {len(rows)}")
    lines.append("")
    lines.append("### Aggregated (mean/min/max over scenes)")
    lines.append("")
    lines.append("| dataset | view | variant | n | t@10k mean (min) | t@10k min/max | t@30k mean (min) | t@30k min/max | peak_reserved@30k mean (MB) |")
    lines.append("|---|---:|---|---:|---:|---:|---:|---:|---:|")
    for (dataset, view, variant) in sorted(by_key.keys(), key=lambda k: (str(k[0]), int(k[1]), str(k[2]))):
        bucket = by_key[(dataset, view, variant)]
        t10 = [x for x in (_to_f(r.get("t_10k_min")) for r in bucket) if x is not None]
        t30 = [x for x in (_to_f(r.get("t_30k_min")) for r in bucket) if x is not None]
        vram = [x for x in (_to_f(r.get("peak_reserved_mb_30k")) for r in bucket) if x is not None]
        def mean(xs: list[float]) -> float | None:
            return None if not xs else sum(xs)/len(xs)
        def mm(xs: list[float]) -> str:
            return "" if not xs else f"{min(xs):.2f}/{max(xs):.2f}"
        lines.append(
            f"| {dataset or ''} | {view} | {variant} | {len(bucket)} | "
            f"{'' if mean(t10) is None else f'{mean(t10):.2f}'} | {mm(t10)} | "
            f"{'' if mean(t30) is None else f'{mean(t30):.2f}'} | {mm(t30)} | "
            f"{'' if mean(vram) is None else f'{mean(vram):.1f}'} |"
        )

    lines.append("")
    lines.append("### Per-run rows")
    lines.append("")
    lines.append("| dataset | view | variant | scene | t@10k (min) | t@30k (min) | peak_alloc@30k (MB) | peak_reserved@30k (MB) |")
    lines.append("|---|---:|---|---|---:|---:|---:|---:|")
    for r in sorted(rows, key=lambda x: (str(x.get("dataset")), int(x["view"]), str(x["variant"]), str(x["scene"]))):
        def fmt(x: Any, nd: int = 2) -> str:
            try:
                return f"{float(x):.{nd}f}"
            except Exception:
                return ""
        lines.append(
            f"| {r.get('dataset') or ''} | {int(r['view'])} | {r['variant']} | {r['scene']} | "
            f"{fmt(r.get('t_10k_min'),2)} | {fmt(r.get('t_30k_min'),2)} | {fmt(r.get('peak_alloc_mb_30k'),1)} | {fmt(r.get('peak_reserved_mb_30k'),1)} |"
        )

    out_md = Path(args.out_md).resolve()
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote CSV: {out_csv}")
    print(f"Wrote MD : {out_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


