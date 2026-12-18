#!/usr/bin/env python3
"""
Compile structured questions.json (single file or directory of shard JSONs)
into a self-contained offline interactive quiz HTML using assets/quiz_template.html.
"""
import argparse
import html
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from md_to_html_pdf import format_inline  # noqa: E402


REQUIRED_FIELDS = ("id", "type", "chapter", "stem", "answer")


def load_questions(src_path: Path) -> list[dict]:
    items = []
    files = sorted(src_path.glob("*.json")) if src_path.is_dir() else [src_path]
    if not files:
        raise SystemExit(f"[ERROR] No JSON files found at {src_path}")
    for fp in files:
        data = json.loads(fp.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "questions" in data:
            data = data["questions"]
        if not isinstance(data, list):
            raise SystemExit(f"[ERROR] {fp} must contain a JSON array of questions.")
        items.extend(data)
    return items


def format_field(text: str) -> str:
    if not text:
        return ""
    lines = str(text).splitlines()
    return "<br/>".join(format_inline(ln) for ln in lines)


def normalize_questions(raw_qs: list[dict]) -> list[dict]:
    seen_ids = set()
    normalized = []
    for idx, q in enumerate(raw_qs):
        for req in REQUIRED_FIELDS:
            if not q.get(req):
                raise SystemExit(f"[ERROR] Question index {idx} (id={q.get('id')}) missing required field: {req}")
        qid = str(q["id"]).strip()
        if qid in seen_ids:
            raise SystemExit(f"[ERROR] Duplicate question ID found: {qid}")
        seen_ids.add(qid)

        out = dict(q)
        out["id"] = qid
        out["stem"] = format_field(out["stem"])
        out["answer"] = format_field(out["answer"])
        if out.get("analysis"):
            out["analysis"] = format_field(out["analysis"])
        if isinstance(out.get("options"), list):
            out["options"] = [format_inline(str(opt)) for opt in out["options"]]
        if out.get("is_sim") is None:
            out["is_sim"] = qid.upper().startswith("SIM-")
        normalized.append(out)
    return normalized


def main():
    p = argparse.ArgumentParser(description="Build Mode C offline interactive quiz HTML from JSON.")
    p.add_argument("--questions", required=True, help="Path to questions.json or directory of *.json shards")
    p.add_argument("--title", required=True, help="Course quiz app title")
    p.add_argument("--subtitle", default="离线单文件交互刷题系统｜支持章节/题型/真题整卷/模拟模考/采分点自评/错题本", help="Header subtitle")
    p.add_argument("--out", required=True, help="Output HTML file path")
    p.add_argument("--template", default=str(SKILL_DIR / "assets" / "quiz_template.html"))
    args = p.parse_args()

    raw_qs = load_questions(Path(args.questions).resolve())
    questions = normalize_questions(raw_qs)

    tpl_text = Path(args.template).read_text(encoding="utf-8")
    json_payload = json.dumps(questions, ensure_ascii=False).replace("</", "<\\/")

    final_html = (
        tpl_text.replace("__APP_TITLE__", html.escape(args.title))
        .replace("__COURSE_META__", html.escape(args.subtitle))
        .replace("__QUIZ_DATA_JSON__", json_payload)
    )

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(final_html, encoding="utf-8")

    sim_counts = {}
    real_count = 0
    for q in questions:
        if q.get("is_sim"):
            sset = str(q.get("sim_set") or "SIM")
            sim_counts[sset] = sim_counts.get(sset, 0) + 1
        else:
            real_count += 1

    print(
        f"[OK] Built interactive quiz HTML: {out_path} ({out_path.stat().st_size} bytes) | "
        f"Total={len(questions)}, Real={real_count}, Sim={sim_counts}"
    )


if __name__ == "__main__":
    main()
