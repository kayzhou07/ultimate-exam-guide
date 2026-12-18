#!/usr/bin/env python3
"""
Course Material Classifier & Non-Destructive Preprocessor for `ultimate-exam-guide`.

Scans a course directory, classifies files into the 3 mandatory + 3 recommended
material categories, checks completeness, and optionally extracts scanned textbook
pages, converts PPT/PPTX via LibreOffice, extracts DOCX (incl. <m:oMath>), and
chunks long lecture audio files into 10-minute .m4a segments for native read_file.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

TEXTBOOK_KW = ["教材", "课本", "教程", "教科书", "西方经济学", "原理", "上下册", "上册", "下册", "textbook", "book"]
SLIDE_EXTS = {".ppt", ".pptx", ".key"}
AUDIO_EXTS = {".m4a", ".mp3", ".wav", ".aac", ".ogg", ".flac"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".heic", ".webp", ".tif", ".tiff"}
EXAM_KW = ["真题", "试卷", "期末", "期中", "a卷", "b卷", "试题", "考试", "考卷", "exam", "paper", "midterm", "final"]
EXERCISE_KW = ["题库", "练习", "习题", "作业", "思考题", "刷题", "模拟", "自测", "workbook", "homework", "quiz"]
NOTE_KW = ["板书", "笔记", "重点", "划重点", "复习", "背诵", "讲义", "公式", "手册", "大纲", "精解", "notes", "summary", "cheatsheet"]


def is_scanned_pdf(pdf_path: Path) -> dict:
    import fitz
    doc = fitz.open(str(pdf_path))
    n = len(doc)
    sample_idx = sorted(set([0, 1, 2, min(10, n - 1), n // 2, max(0, n - 2)]))
    text_pages = 0
    total_chars = 0
    for idx in sample_idx:
        if 0 <= idx < n:
            t = doc[idx].get_text().strip()
            total_chars += len(t)
            if len(t) > 25:
                text_pages += 1
    return {
        "pages": n,
        "sampled_pages": len(sample_idx),
        "sampled_text_pages": text_pages,
        "sampled_chars": total_chars,
        "needs_ocr": text_pages == 0 or (n > 30 and total_chars < 200),
    }


def classify_file(path: Path) -> tuple[str, dict]:
    name = path.name.lower()
    ext = path.suffix.lower()
    size = path.stat().st_size
    meta = {"path": str(path), "name": path.name, "ext": ext, "size_bytes": size}

    if ext in AUDIO_EXTS:
        return "audio", meta
    if ext in SLIDE_EXTS:
        return "slides", meta
    if ext in IMAGE_EXTS:
        if any(k in name for k in EXAM_KW):
            return "past_exams", meta
        if any(k in name for k in EXERCISE_KW):
            return "exercises", meta
        return "board_notes", meta
    if ext == ".pdf":
        info = is_scanned_pdf(path)
        meta.update(info)
        if any(k in name for k in EXAM_KW) and not any(k in name for k in ["讲义", "精解", "大纲"]):
            return "past_exams", meta
        if any(k in name for k in EXERCISE_KW):
            return "exercises", meta
        if any(k in name for k in NOTE_KW):
            return "board_notes", meta
        if any(k in name for k in TEXTBOOK_KW) or info["pages"] >= 80:
            return "textbook", meta
        if "课件" in name or "ppt" in name or "第" in name and "讲" in name:
            return "slides", meta
        return "board_notes", meta
    if ext in {".docx", ".doc"}:
        if any(k in name for k in EXAM_KW):
            return "past_exams", meta
        if any(k in name for k in EXERCISE_KW):
            return "exercises", meta
        return "board_notes", meta
    if ext in {".html", ".htm", ".md", ".txt", ".xlsx", ".csv"}:
        if any(k in name for k in EXAM_KW):
            return "past_exams", meta
        if any(k in name for k in EXERCISE_KW):
            return "exercises", meta
        return "board_notes", meta
    return "other", meta


def extract_docx_full_text(docx_path: Path, out_txt: Path):
    with zipfile.ZipFile(str(docx_path)) as z:
        xml_data = z.read("word/document.xml")
    root = ET.fromstring(xml_data)
    lines = []
    for p in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
        texts = [el.text for el in p.iter() if el.tag.endswith("}t") and el.text]
        line = "".join(texts).strip()
        if line:
            lines.append(line)
    out_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines)


def preprocess_materials(manifest: dict, work_dir: Path):
    import fitz

    work_dir.mkdir(parents=True, exist_ok=True)

    # 1. Textbook extraction (image dump for scanned PDFs; text dump for native PDFs)
    tb_dir = work_dir / "textbook_extracted"
    tb_dir.mkdir(exist_ok=True)
    for idx, tb in enumerate(manifest["categories"]["textbook"]):
        p = Path(tb["path"])
        if p.suffix.lower() != ".pdf":
            continue
        doc = fitz.open(str(p))
        if tb.get("needs_ocr"):
            img_dir = tb_dir / f"tb_{idx}_pages"
            img_dir.mkdir(exist_ok=True)
            for pi, page in enumerate(doc):
                out_base = img_dir / f"page_{pi+1:03d}"
                imgs = page.get_images(full=True)
                if len(imgs) == 1:
                    base_img = doc.extract_image(imgs[0][0])
                    (img_dir / f"page_{pi+1:03d}.{base_img['ext']}").write_bytes(base_img["image"])
                else:
                    page.get_pixmap(dpi=250).save(str(out_base) + ".png")
            tb["extracted_pages_dir"] = str(img_dir)
        else:
            out_txt = tb_dir / f"tb_{idx}_native.txt"
            chunks = [f"=== PAGE {pi+1} ===\n{page.get_text()}" for pi, page in enumerate(doc)]
            out_txt.write_text("\n".join(chunks), encoding="utf-8")
            tb["extracted_text"] = str(out_txt)

def find_soffice() -> str | None:
    """Locate LibreOffice soffice binary across macOS, Linux, and Windows."""
    for cand in [
        "soffice",
        "libreoffice",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        rf"{os.environ.get('ProgramFiles', r'C:\Program Files')}\LibreOffice\program\soffice.exe",
        rf"{os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')}\LibreOffice\program\soffice.exe",
    ]:
        if os.path.sep in cand or (os.path.altsep and os.path.altsep in cand):
            if os.path.isfile(cand):
                return cand
        else:
            found = shutil.which(cand)
            if found:
                return found
    return None


def extract_pptx_xml_fallback(pptx_path: Path) -> str:
    """Pure-Python stdlib fallback to extract slide text from .pptx archives."""
    slides_out = []
    with zipfile.ZipFile(pptx_path, "r") as zf:
        slide_names = sorted(
            [n for n in zf.namelist() if re.match(r"^ppt/slides/slide\d+\.xml$", n)],
            key=lambda n: int(re.search(r"slide(\d+)\.xml$", n).group(1)),
        )
        for idx, name in enumerate(slide_names, 1):
            root = ET.fromstring(zf.read(name))
            texts = [elem.text.strip() for elem in root.iter() if elem.tag.endswith("}t") and elem.text and elem.text.strip()]
            slides_out.append(f"--- Slide {idx} ---\n" + "\n".join(texts))
    return "\n".join(slides_out)


    # 2. Slides conversion (.ppt/.pptx -> PDF -> text, with pure-Python .pptx XML fallback)
    slides_dir = work_dir / "slides_extracted"
    slides_dir.mkdir(exist_ok=True)
    ppt_files = [s["path"] for s in manifest["categories"]["slides"] if s["ext"] in {".ppt", ".pptx"}]
    if ppt_files:
        soffice = find_soffice()
        if soffice:
            subprocess.run(
                [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(slides_dir), *ppt_files],
                check=False,
            )
    converted_stems = set()
    for pdf_p in sorted(slides_dir.glob("*.pdf")):
        doc = fitz.open(str(pdf_p))
        txt = "\n".join(f"--- Slide {i+1} ---\n{pg.get_text().strip()}" for i, pg in enumerate(doc))
        (slides_dir / f"{pdf_p.stem}.txt").write_text(txt, encoding="utf-8")
        converted_stems.add(pdf_p.stem)
    for ppt_str in ppt_files:
        ppt_p = Path(ppt_str)
        if ppt_p.suffix.lower() == ".pptx" and ppt_p.stem not in converted_stems:
            txt = extract_pptx_xml_fallback(ppt_p)
            (slides_dir / f"{ppt_p.stem}.txt").write_text(txt, encoding="utf-8")

    # 3. Past exams & exercises extraction (.pdf / .docx)
    ex_dir = work_dir / "exams_and_exercises"
    ex_dir.mkdir(exist_ok=True)
    for item in manifest["categories"]["past_exams"] + manifest["categories"]["exercises"]:
        p = Path(item["path"])
        if p.suffix.lower() == ".pdf":
            doc = fitz.open(str(p))
            txt = "\n".join(f"--- Page {i+1} ---\n{pg.get_text()}" for i, pg in enumerate(doc))
            out_t = ex_dir / f"{p.stem}.txt"
            out_t.write_text(txt, encoding="utf-8")
            item["extracted_text"] = str(out_t)
        elif p.suffix.lower() == ".docx":
            out_t = ex_dir / f"{p.stem}.txt"
            extract_docx_full_text(p, out_t)
            item["extracted_text"] = str(out_t)

    # 4. Audio chunking (10-min segments via ffmpeg for reliable native read_file)
    aud_dir = work_dir / "audio_chunks"
    aud_dir.mkdir(exist_ok=True)
    ffprobe_bin = shutil.which("ffprobe") or ("/opt/homebrew/bin/ffprobe" if os.path.exists("/opt/homebrew/bin/ffprobe") else None)
    ffmpeg_bin = shutil.which("ffmpeg") or ("/opt/homebrew/bin/ffmpeg" if os.path.exists("/opt/homebrew/bin/ffmpeg") else None)
    for idx, aud in enumerate(manifest["categories"]["audio"]):
        p = Path(aud["path"])
        if not ffprobe_bin or not ffmpeg_bin:
            aud["needs_ffmpeg"] = True
            aud["chunks"] = [str(p)]
            continue
        dur_str = subprocess.check_output(
            [ffprobe_bin, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(p)],
            text=True,
        ).strip()
        dur = float(dur_str) if dur_str else 0.0
        aud["duration_seconds"] = dur
        if dur > 620:
            seg_pattern = str(aud_dir / f"aud_{idx}_seg_%02d.m4a")
            subprocess.run(
                [ffmpeg_bin, "-y", "-i", str(p), "-f", "segment", "-segment_time", "600", "-c", "copy", "-reset_timestamps", "1", seg_pattern],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            aud["chunks"] = sorted(str(x) for x in aud_dir.glob(f"aud_{idx}_seg_*.m4a"))
        else:
            aud["chunks"] = [str(p)]


def main():
    parser = argparse.ArgumentParser(description="Scan and preprocess course materials for ultimate-exam-guide.")
    parser.add_argument("--course-dir", required=True, help="Directory containing user's course materials.")
    parser.add_argument("--work-dir", default=None, help="Output directory for intermediate extractions.")
    parser.add_argument("--dry-run", action="store_true", help="Only classify materials and check mandatory items.")
    args = parser.parse_args()

    course_dir = Path(args.course_dir).expanduser().resolve()
    work_dir = Path(args.work_dir).expanduser().resolve() if args.work_dir else (course_dir / "_提取中间数据")

    categories = {
        "textbook": [],
        "slides": [],
        "past_exams": [],
        "audio": [],
        "exercises": [],
        "board_notes": [],
        "other": [],
    }

    skip_dirs = {"_提取中间数据", "_intermediate"}
    for root, dirs, files in os.walk(course_dir):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in skip_dirs and "终极复习" not in d]
        for fname in sorted(files):
            if fname.startswith("."):
                continue
            fpath = Path(root) / fname
            cat, meta = classify_file(fpath)
            categories[cat].append(meta)

    missing_mandatory = []
    for req, label in [("textbook", "原课本"), ("slides", "原PPT课件"), ("past_exams", "历年真题")]:
        if not categories[req]:
            missing_mandatory.append(label)

    manifest = {
        "course_dir": str(course_dir),
        "work_dir": str(work_dir),
        "mandatory_ok": len(missing_mandatory) == 0,
        "missing_mandatory": missing_mandatory,
        "counts": {k: len(v) for k, v in categories.items()},
        "categories": categories,
    }

    if not args.dry_run:
        preprocess_materials(manifest, work_dir)
    else:
        work_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = work_dir / "materials_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== 课程资料盘点结果 ===")
    print(f"目录: {course_dir}")
    print(f"必选三大件检查: {'✅ 齐全' if manifest['mandatory_ok'] else '❌ 缺失: ' + ', '.join(missing_mandatory)}")
    for k, label in [
        ("textbook", "① 原课本(必选)"),
        ("slides", "② 原PPT课件(必选)"),
        ("past_exams", "③ 历年真题(必选)"),
        ("audio", "④ 复习课录音(推荐)"),
        ("exercises", "⑤ 题库/课后题/作业(推荐)"),
        ("board_notes", "⑥ 板书/笔记/讲义(推荐)"),
    ]:
        names = [x["name"] for x in categories[k]]
        print(f"  {label}: {len(names)} 个 -> {names[:6]}{'...' if len(names) > 6 else ''}")
    print(f"清单已写入: {manifest_path}")


if __name__ == "__main__":
    main()
