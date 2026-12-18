#!/usr/bin/env python3
"""
100% Question Coverage, Anti-Laziness Strict Gate, Quiz HTML, and PDF Visual QA Helper.
"""
import argparse
import json
import re
from pathlib import Path

LAZY_PATTERNS = [
    r"(?:此处|以下|过程|推导|详解|解析|答案)(?:从)?略",
    r"详见(?:原书|教材|课本|PPT|上文|前面)",
    r"请?(?:读者|同学|学生)?自行(?:查阅|复习|推导|完成|补充)",
    r"同上(?:略)?",
    r"以此类推(?:不再赘述)?",
    r"因篇幅所限",
    r"\bTODO\b",
    r"\bTBD\b",
    r"……\s*（略）",
]
LAZY_RE = re.compile("|".join(LAZY_PATTERNS))
ANSWER_MARKER_RE = re.compile(r"(答案|解析|采分点|解答|参考答案|评分标准)")


def find_lazy_hits(text: str) -> list[tuple[int, str, str]]:
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        m = LAZY_RE.search(line)
        if m:
            hits.append((lineno, m.group(0), line.strip()[:80]))
    return hits


def check_html_cleanliness(h: str) -> list[str]:
    errors = []
    start = h.find("<main")
    body = h[start:] if start != -1 else h
    script_pos = body.find("<script")
    if script_pos != -1:
        body = body[:script_pos]
    unreplaced_svg = len(re.findall(r"<!--\s*SVG:", h))
    stray_cmds = sorted(set(re.findall(r"\\[A-Za-z]+", body)))
    stray_dollars = re.findall(r"\$[^<]{1,40}", body)
    print(f"[AUDIT] Unreplaced SVG markers: {unreplaced_svg}")
    print(f"[AUDIT] Stray LaTeX commands in HTML: {stray_cmds}")
    print(f"[AUDIT] Stray $ tokens in HTML: {len(stray_dollars)}")
    if unreplaced_svg or stray_cmds or stray_dollars:
        errors.append("HTML contains unreplaced SVG markers or stray LaTeX/$ tokens.")
    return errors


def check_quiz_html(quiz_path: Path, inventory_ids: list[str], strict: bool, no_sim_check: bool) -> list[str]:
    errors = []
    raw = quiz_path.read_text(encoding="utf-8")
    m = re.search(r'<script[^>]*id=["\']quiz-data["\'][^>]*>(.*?)</script>', raw, re.DOTALL)
    if not m:
        return [f"Missing <script id=\"quiz-data\" type=\"application/json\"> in {quiz_path}"]
    try:
        questions = json.loads(m.group(1).strip())
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON inside quiz-data: {exc}"]

    if not isinstance(questions, list):
        return ["quiz-data JSON must be a list of question objects."]

    qmap = {str(q.get("id", "")): q for q in questions}
    missing = [qid for qid in inventory_ids if qid not in qmap]
    print(f"[AUDIT] Quiz JSON items: {len(questions)} | Inventory covered: {len(inventory_ids) - len(missing)}/{len(inventory_ids)}")
    if missing:
        errors.append(f"Missing inventory IDs in quiz-data: {missing}")

    if not no_sim_check:
        sim_sets = set()
        for q in questions:
            qid = str(q.get("id", "")).upper()
            sset = str(q.get("sim_set") or "").upper()
            if sset in {"A", "B", "C"}:
                sim_sets.add(sset)
            elif qid.startswith("SIM-A"):
                sim_sets.add("A")
            elif qid.startswith("SIM-B"):
                sim_sets.add("B")
            elif qid.startswith("SIM-C"):
                sim_sets.add("C")
        print(f"[AUDIT] Simulated exam sets detected: {sorted(sim_sets)}")
        if len(sim_sets) < 3:
            errors.append(f"Mode C requires >=3 simulated exam sets (A/B/C), found: {sorted(sim_sets)}")

    if strict:
        incomplete = []
        lazy_items = []
        stray_tex = []
        for q in questions:
            qid = str(q.get("id", "<no-id>"))
            stem = str(q.get("stem") or "").strip()
            ans = str(q.get("answer") or "").strip()
            analysis = str(q.get("analysis") or "").strip()
            rubric = q.get("rubric") or []
            if not stem or not ans or (not analysis and not rubric):
                incomplete.append(qid)
            combined = "\n".join([stem, ans, analysis])
            if LAZY_RE.search(combined):
                lazy_items.append(qid)
            if re.search(r"\\[A-Za-z]+", combined) or re.search(r"\$[^<]{1,40}", combined):
                stray_tex.append(qid)
        if incomplete:
            errors.append(f"Quiz questions missing stem/answer/(analysis|rubric): {incomplete[:15]}")
        if lazy_items:
            errors.append(f"Quiz questions containing lazy placeholder phrases: {lazy_items[:15]}")
        if stray_tex:
            errors.append(f"Quiz questions containing unconverted LaTeX/$ tokens: {stray_tex[:15]}")

    return errors


def main():
    p = argparse.ArgumentParser(description="Audit 100% question coverage, anti-laziness, and output cleanliness.")
    p.add_argument("--inventory", required=True, help="Path to all_questions_inventory.json")
    p.add_argument("--target", required=True, help="Path to final .md or .html deliverable")
    p.add_argument("--html", default=None, help="Optional HTML file to check for stray LaTeX/$ or SVG markers")
    p.add_argument("--quiz-html", default=None, help="Optional Mode C quiz HTML file to validate embedded quiz-data JSON")
    p.add_argument("--pdf", default=None, help="Optional PDF file to render preview PNGs")
    p.add_argument("--preview-dir", default=None, help="Directory to save rendered PNG previews")
    p.add_argument("--strict", action="store_true", help="Enable anti-laziness & per-question completeness gate")
    p.add_argument("--min-chars", type=int, default=0, help="Fail if target character count is below this threshold")
    p.add_argument("--no-sim-check", action="store_true", help="Skip >=3 simulation exam sets check for --quiz-html")
    args = p.parse_args()

    qs = json.loads(Path(args.inventory).read_text(encoding="utf-8"))
    inventory_ids = [str(q["id"]) for q in qs]
    target_txt = Path(args.target).read_text(encoding="utf-8")

    errors = []

    missing = [qid for qid in inventory_ids if qid not in target_txt]
    print(f"[AUDIT] Questions covered: {len(inventory_ids) - len(missing)}/{len(inventory_ids)} (Missing: {len(missing)})")
    if missing:
        print(f"[ERROR] Missing question IDs: {missing}")
        errors.append("Missing question IDs in target.")

    if args.min_chars and len(target_txt) < args.min_chars:
        msg = f"Target length {len(target_txt)} is below --min-chars {args.min_chars}."
        print(f"[ERROR] {msg}")
        errors.append(msg)

    if args.strict and not args.quiz_html:
        lazy_hits = find_lazy_hits(target_txt)
        print(f"[AUDIT] Strict anti-laziness hits: {len(lazy_hits)}")
        if lazy_hits:
            for lineno, phrase, snippet in lazy_hits[:10]:
                print(f"  [LAZY L{lineno}] '{phrase}' -> {snippet}")
            errors.append(f"Found {len(lazy_hits)} lazy placeholder phrases in target.")

        stub_ids = []
        for qid in inventory_ids:
            pos = target_txt.find(qid)
            if pos != -1:
                window = target_txt[pos : pos + 1200]
                if not ANSWER_MARKER_RE.search(window):
                    stub_ids.append(qid)
        print(f"[AUDIT] Strict bare-stub questions (no answer/analysis nearby): {len(stub_ids)}")
        if stub_ids:
            print(f"  [STUB IDs] {stub_ids[:15]}")
            errors.append(f"Found {len(stub_ids)} questions lacking nearby answer/explanation.")

    if args.html:
        errors.extend(check_html_cleanliness(Path(args.html).read_text(encoding="utf-8")))

    if args.quiz_html:
        errors.extend(check_quiz_html(Path(args.quiz_html), inventory_ids, args.strict, args.no_sim_check))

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

    if errors:
        for e in errors:
            print(f"[FAIL] {e}")
        raise SystemExit(1)
    print("[PASS] All coverage & cleanliness audits succeeded.")


if __name__ == "__main__":
    main()
