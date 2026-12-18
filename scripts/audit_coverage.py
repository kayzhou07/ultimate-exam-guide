#!/usr/bin/env python3
"""
100% Question Coverage, HTML/LaTeX Cleanliness, and PDF Visual QA Helper.
"""
import argparse
import json
import os
import re
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description="Audit 100% question coverage and output cleanliness.")
    p.add_argument("--inventory", required=True, help="Path to all_questions_inventory.json")
    p.add_argument("--target", required=True, help="Path to final .md or .html deliverable")
    p.add_argument("--html", default=None, help="Optional HTML file to check for stray LaTeX/$ or SVG markers")
    p.add_argument("--pdf", default=None, help="Optional PDF file to render preview PNGs")
    p.add_argument("--preview-dir", default=None, help="Directory to save rendered PNG previews")
    args = p.parse_args()

    qs = json.loads(Path(args.inventory).read_text(encoding="utf-8"))
    target_txt = Path(args.target).read_text(encoding="utf-8")

    missing = []
    for q in qs:
        qid = q["id"]
        if qid not in target_txt:
            missing.append(qid)

    print(f"[AUDIT] Questions covered: {len(qs) - len(missing)}/{len(qs)} (Missing: {len(missing)})")
    if missing:
        print(f"[ERROR] Missing question IDs: {missing}")

    if args.html:
        h = Path(args.html).read_text(encoding="utf-8")
        body = h[h.find("<main"):] if "<main" in h else h
        unreplaced_svg = len(re.findall(r"<!--\s*SVG:", h))
        stray_cmds = sorted(set(re.findall(r"\\[A-Za-z]+", body)))
        stray_dollars = re.findall(r"\$[^<]{1,40}", body)
        print(f"[AUDIT] Unreplaced SVG markers: {unreplaced_svg}")
        print(f"[AUDIT] Stray LaTeX commands in HTML: {stray_cmds}")
        print(f"[AUDIT] Stray $ tokens in HTML: {len(stray_dollars)}")
        if unreplaced_svg or stray_cmds or stray_dollars:
            raise SystemExit(1)

    if args.pdf and args.preview_dir:
        import fitz
        doc = fitz.open(args.pdf)
        out_dir = Path(args.preview_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        n = len(doc)
        sample_indices = sorted(set([0, min(4, n - 1), n // 3, (2 * n) // 3, max(0, n - 1)]))
        for idx in sample_indices:
            out_png = out_dir / f"preview_p{idx+1:03d}.png"
            doc[idx].get_pixmap(dpi=150).save(str(out_png))
            print(f"[PREVIEW] Rendered page {idx+1}/{n} -> {out_png}")

    if missing:
        raise SystemExit(1)
    print("[PASS] All coverage & cleanliness audits succeeded.")


if __name__ == "__main__":
    main()
