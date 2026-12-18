#!/usr/bin/env python3
"""
Chapter-by-chapter micro-batch tracker and lossless merger for ultimate-exam-guide.
Prevents output truncation/shrinkage by enforcing per-chapter disk checkpoints.
"""
import argparse
import json
import sys
from pathlib import Path


def _safe_filename(cid: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in cid).strip("_")
    return f"{cleaned or 'chapter'}.md"


def load_progress(work_dir: Path) -> tuple[Path, dict]:
    prog_path = work_dir / "progress.json"
    if not prog_path.exists():
        raise SystemExit(f"[ERROR] progress.json not found in {work_dir}. Run `init` first.")
    data = json.loads(prog_path.read_text(encoding="utf-8"))
    return prog_path, data


def refresh_status(work_dir: Path, data: dict) -> dict:
    ch_dir = work_dir / "chapters"
    for ch in data.get("chapters", []):
        fpath = ch_dir / ch["file"]
        expected = ch.get("expected_question_ids") or []
        min_chars = int(ch.get("min_chars") or 0)
        if not fpath.exists():
            ch["actual_chars"] = 0
            ch["missing_question_ids"] = list(expected)
            ch["status"] = "pending"
            continue
        txt = fpath.read_text(encoding="utf-8")
        actual_chars = len(txt.strip())
        missing_q = [qid for qid in expected if qid not in txt]
        ch["actual_chars"] = actual_chars
        ch["missing_question_ids"] = missing_q
        if actual_chars == 0 or actual_chars < min_chars or missing_q:
            ch["status"] = "incomplete"
        else:
            ch["status"] = "done"
    return data


def cmd_init(args):
    work_dir = Path(args.work_dir).resolve()
    ch_dir = work_dir / "chapters"
    ch_dir.mkdir(parents=True, exist_ok=True)

    raw_chapters = []
    if args.chapters_json:
        raw_chapters = json.loads(Path(args.chapters_json).read_text(encoding="utf-8"))
    elif args.chapters:
        for item in args.chapters.split(","):
            item = item.strip()
            if not item:
                continue
            if ":" in item:
                cid, title = item.split(":", 1)
            else:
                cid, title = item, item
            raw_chapters.append({"id": cid.strip(), "title": title.strip()})
    else:
        raise SystemExit("[ERROR] Provide either --chapters-json or --chapters.")

    normalized = []
    for idx, entry in enumerate(raw_chapters):
        if isinstance(entry, str):
            cid = f"ch{idx:02d}"
            title = entry
            fname = _safe_filename(cid)
            expected = []
            min_chars = 0
        else:
            cid = str(entry.get("id") or f"ch{idx:02d}")
            title = str(entry.get("title") or cid)
            fname = str(entry.get("file") or _safe_filename(cid))
            expected = [str(x) for x in (entry.get("expected_question_ids") or [])]
            min_chars = int(entry.get("min_chars") or 0)
        normalized.append({
            "id": cid,
            "title": title,
            "file": fname,
            "expected_question_ids": expected,
            "min_chars": min_chars,
            "actual_chars": 0,
            "missing_question_ids": list(expected),
            "status": "pending",
        })

    data = {"chapters_dir": str(ch_dir), "chapters": normalized}
    data = refresh_status(work_dir, data)
    prog_path = work_dir / "progress.json"
    prog_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Initialized {len(normalized)} chapter slots -> {prog_path}")


def cmd_status(args):
    work_dir = Path(args.work_dir).resolve()
    prog_path, data = load_progress(work_dir)
    data = refresh_status(work_dir, data)
    prog_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    pending_or_bad = []
    print("=== Chapter Batch Progress ===")
    for ch in data["chapters"]:
        miss = ch.get("missing_question_ids") or []
        miss_note = f" | missing_q={miss}" if miss else ""
        print(
            f"- [{ch['status'].upper():10s}] {ch['file']} ({ch['title']}) "
            f"| chars={ch['actual_chars']}/{ch.get('min_chars', 0)}{miss_note}"
        )
        if ch["status"] != "done":
            pending_or_bad.append(ch["id"])

    print(f"Summary: {len(data['chapters']) - len(pending_or_bad)}/{len(data['chapters'])} done.")
    if pending_or_bad:
        print(f"Remaining chapters: {pending_or_bad}")
        if args.fail_on_pending:
            raise SystemExit(1)


def cmd_merge(args):
    work_dir = Path(args.work_dir).resolve()
    prog_path, data = load_progress(work_dir)
    data = refresh_status(work_dir, data)
    prog_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    ch_dir = work_dir / "chapters"
    problems = []
    parts = []
    for ch in data["chapters"]:
        fpath = ch_dir / ch["file"]
        if ch["status"] != "done":
            problems.append(
                f"{ch['file']} (status={ch['status']}, chars={ch['actual_chars']}/{ch.get('min_chars', 0)}, "
                f"missing_q={ch.get('missing_question_ids', [])})"
            )
        if fpath.exists():
            txt = fpath.read_text(encoding="utf-8").strip()
            if txt:
                parts.append(txt)

    if args.require_all and problems:
        print("[ERROR] Cannot merge with --require-all. Unfinished chapters:")
        for p in problems:
            print(f"  - {p}")
        raise SystemExit(1)

    if not parts:
        raise SystemExit("[ERROR] No non-empty chapter files found to merge.")

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    merged = "\n\n---\n\n".join(parts) + "\n"
    out_path.write_text(merged, encoding="utf-8")
    print(f"[OK] Merged {len(parts)} chapters ({len(merged)} chars) -> {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Manage single-chapter micro-batch writing and merge.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Initialize progress.json and chapters directory.")
    p_init.add_argument("--work-dir", required=True)
    p_init.add_argument("--chapters-json", default=None)
    p_init.add_argument("--chapters", default=None, help='Comma-separated list like "ch00:卷首,ch01:第1章"')

    p_stat = sub.add_parser("status", help="Inspect chapter completion status.")
    p_stat.add_argument("--work-dir", required=True)
    p_stat.add_argument("--fail-on-pending", action="store_true")

    p_merge = sub.add_parser("merge", help="Merge chapter files in order into final Markdown.")
    p_merge.add_argument("--work-dir", required=True)
    p_merge.add_argument("--out", required=True)
    p_merge.add_argument("--require-all", action="store_true")

    args = parser.parse_args()
    if args.cmd == "init":
        cmd_init(args)
    elif args.cmd == "status":
        cmd_status(args)
    elif args.cmd == "merge":
        cmd_merge(args)


if __name__ == "__main__":
    main()
