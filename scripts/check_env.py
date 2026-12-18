#!/usr/bin/env python3
"""Stdlib-only cross-platform environment detector for ultimate-exam-guide."""

import importlib.util
import json
import os
import platform
import shutil
import sys
from pathlib import Path


def find_first(candidates: list[str]) -> str | None:
    """Return the first existing executable path or PATH command."""
    for cand in candidates:
        if os.path.sep in cand or (os.path.altsep and os.path.altsep in cand):
            if os.path.isfile(cand):
                return cand
        else:
            found = shutil.which(cand)
            if found:
                return found
    return None


def detect_env() -> dict:
    system = platform.system()  # Darwin | Windows | Linux
    prog_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    prog_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    local_app = os.environ.get("LOCALAPPDATA", "")

    has_fitz = importlib.util.find_spec("fitz") is not None
    has_pptx_mod = importlib.util.find_spec("pptx") is not None
    has_weasy_mod = importlib.util.find_spec("weasyprint") is not None

    soffice = find_first([
        "soffice",
        "libreoffice",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        rf"{prog_files}\LibreOffice\program\soffice.exe",
        rf"{prog_x86}\LibreOffice\program\soffice.exe",
    ])

    weasyprint_bin = find_first([
        "weasyprint",
        "/opt/homebrew/bin/weasyprint",
        "/usr/local/bin/weasyprint",
    ])

    browser_bin = find_first([
        "google-chrome",
        "chromium",
        "chromium-browser",
        "msedge",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        rf"{prog_files}\Google\Chrome\Application\chrome.exe",
        rf"{prog_x86}\Google\Chrome\Application\chrome.exe",
        rf"{local_app}\Google\Chrome\Application\chrome.exe",
        rf"{prog_files}\Microsoft\Edge\Application\msedge.exe",
        rf"{prog_x86}\Microsoft\Edge\Application\msedge.exe",
    ])

    ffmpeg_bin = find_first(["ffmpeg", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"])
    ffprobe_bin = find_first(["ffprobe", "/opt/homebrew/bin/ffprobe", "/usr/local/bin/ffprobe"])
    swiftc_bin = find_first(["swiftc", "/usr/bin/swiftc"]) if system == "Darwin" else None
    tesseract_bin = find_first([
        "tesseract",
        "/opt/homebrew/bin/tesseract",
        "/usr/local/bin/tesseract",
        rf"{prog_files}\Tesseract-OCR\tesseract.exe",
    ])

    if system == "Darwin" and swiftc_bin:
        recommended_ocr = "apple_vision"
    elif tesseract_bin:
        recommended_ocr = "tesseract"
    else:
        recommended_ocr = "agent_vision"

    if weasyprint_bin or has_weasy_mod:
        recommended_pdf = "weasyprint"
    elif browser_bin:
        recommended_pdf = "browser_headless"
    else:
        recommended_pdf = "html_only"

    install_hints = {}
    if not has_fitz:
        install_hints["pymupdf"] = "pip install pymupdf"
    if not ffmpeg_bin or not ffprobe_bin:
        if system == "Darwin":
            install_hints["ffmpeg"] = "brew install ffmpeg"
        elif system == "Windows":
            install_hints["ffmpeg"] = "winget install Gyan.FFmpeg"
        else:
            install_hints["ffmpeg"] = "sudo apt-get install -y ffmpeg"
    if recommended_pdf == "html_only":
        if system == "Darwin":
            install_hints["pdf"] = "brew install weasyprint  # or install Google Chrome"
        elif system == "Windows":
            install_hints["pdf"] = "winget install Google.Chrome  # or pip install weasyprint"
        else:
            install_hints["pdf"] = "pip install weasyprint  # or sudo apt-get install -y chromium"
    if recommended_ocr == "agent_vision":
        if system == "Windows":
            install_hints["ocr"] = "winget install UB-Mannheim.TesseractOCR"
        elif system == "Linux":
            install_hints["ocr"] = "sudo apt-get install -y tesseract-ocr tesseract-ocr-chi-sim"

    return {
        "os": system,
        "arch": platform.machine(),
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "python_modules": {
            "fitz_pymupdf": has_fitz,
            "python_pptx": has_pptx_mod,
            "weasyprint": has_weasy_mod,
        },
        "tools": {
            "ffmpeg": ffmpeg_bin,
            "ffprobe": ffprobe_bin,
            "swiftc": swiftc_bin,
            "tesseract": tesseract_bin,
            "soffice": soffice,
            "weasyprint_cli": weasyprint_bin,
            "browser_headless": browser_bin,
        },
        "capabilities": {
            "pptx_extraction": True,  # stdlib zipfile XML fallback always available
            "ppt_legacy_extraction": bool(soffice),
            "audio_splitting": bool(ffmpeg_bin and ffprobe_bin),
            "pdf_export": recommended_pdf != "html_only",
        },
        "recommended_ocr": recommended_ocr,
        "recommended_pdf": recommended_pdf,
        "install_hints": install_hints,
    }


if __name__ == "__main__":
    print(json.dumps(detect_env(), ensure_ascii=False, indent=2))
