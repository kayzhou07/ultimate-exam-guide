#!/usr/bin/env python3
"""
Generic Markdown -> Offline Interactive HTML + Fast WeasyPrint PDF compiler.
Supports Mode A (openbook high-density + instant search box) & Mode B (passguide).
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

GREEK_MAP = {
    r'\alpha': 'α', r'\beta': 'β', r'\gamma': 'γ', r'\delta': 'δ', r'\Delta': 'Δ',
    r'\varepsilon': 'ε', r'\epsilon': 'ε', r'\pi': 'π', r'\sigma': 'σ', r'\lambda': 'λ',
    r'\mu': 'μ', r'\rho': 'ρ', r'\theta': 'θ', r'\phi': 'φ', r'\omega': 'ω', r'\Omega': 'Ω',
    r'\times': '×', r'\cdot': '·', r'\div': '÷', r'\approx': '≈', r'\neq': '≠', r'\ne': '≠',
    r'\le': '≤', r'\leq': '≤', r'\ge': '≥', r'\geq': '≥', r'\ll': '≪', r'\gg': '≫', r'\in': '∈',
    r'\to': '→', r'\rightarrow': '→', r'\longrightarrow': '→', r'\Rightarrow': '⇒',
    r'\Longrightarrow': '⟹', r'\implies': '⇒', r'\iff': '⇔', r'\leftrightarrow': '↔',
    r'\uparrow': '↑', r'\downarrow': '↓', r'\infty': '∞', r'\sum': '∑', r'\prod': '∏',
    r'\equiv': '≡', r'\pm': '±', r'\cdots': '⋯', r'\dots': '…', r'\circ': '°', r'\sim': '∼',
    r'\ln': 'ln', r'\log': 'log', r'\exp': 'exp', r'\max': 'max', r'\min': 'min',
    r'\left': '', r'\right': '', r'\big': '',
    r'\quad': '　', r'\qquad': '　　', r'\,': ' ', r'\;': ' ', r'\ ': ' ',
}


def latex_to_html(expr: str) -> str:
    s = html.escape(expr.strip())
    s = re.sub(r'\\text\{([^}]*)\}', r'\1', s)
    s = re.sub(r'\\mathrm\{([^}]*)\}', r'\1', s)
    s = re.sub(r'\\mathbf\{([^}]*)\}', r'<b>\1</b>', s)
    s = re.sub(r'\\dot\{([^}]*)\}', r'\1&#x0307;', s)
    s = re.sub(r'\\tilde\{([^}]*)\}', r'\1&#x0303;', s)
    s = re.sub(r'\\tag\{([^}]*)\}', r'　（式 \1）', s)
    s = re.sub(r'\\xrightarrow\{([^}]*)\}', r' —[\1]→ ', s)
    s = re.sub(r'\\overline\{([^}]*)\}', r'<span style="text-decoration:overline">\1</span>', s)
    s = re.sub(r'\\bar\{([^}]*)\}', r'<span style="text-decoration:overline">\1</span>', s)
    s = re.sub(r'\\sqrt\{([^}]*)\}', r'√(\1)', s)
    s = re.sub(r'\\sum_\{([^}]*)\}\^\{([^}]*)\}', r'∑<sub>\1</sub><sup>\2</sup>', s)
    for k, v in sorted(GREEK_MAP.items(), key=lambda x: -len(x[0])):
        s = s.replace(k, v)
    s = re.sub(r'\^\{([^{}]+)\}', r'<sup>\1</sup>', s)
    s = re.sub(r'_\{([^{}]+)\}', r'<sub>\1</sub>', s)
    s = re.sub(r'\^([A-Za-z0-9*′\']+)', r'<sup>\1</sup>', s)
    s = re.sub(r'_([A-Za-z0-9*]+)', r'<sub>\1</sub>', s)
    for _ in range(4):
        s = re.sub(
            r'\\frac\{([^{}]+)\}\{([^{}]+)\}',
            r'<span class="frac"><span class="num">\1</span><span class="den">\2</span></span>',
            s,
        )
    s = s.replace(r'\{', '{').replace(r'\}', '}').replace(r'\%', '%')
    return f'<span class="math">{s}</span>'


def format_inline(text: str) -> str:
    math_tokens = []

    def save_display_inline(m):
        idx = len(math_tokens)
        math_tokens.append(f'<div class="math-inline-block">{latex_to_html(m.group(1))}</div>')
        return f"@@MATH{idx}@@"

    def save_math(m):
        idx = len(math_tokens)
        math_tokens.append(latex_to_html(m.group(1)))
        return f"@@MATH{idx}@@"

    text = re.sub(r'\$\$([^$\n]+?)\$\$', save_display_inline, text)
    text = re.sub(r'(?<!\\)\$([^$\n]+?)(?<!\\)\$', save_math, text)
    text = text.replace(r'\$', '$')
    text = html.escape(text)
    text = re.sub(r'&lt;br\s*/?&gt;', '<br/>', text)
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<!\*)\*([^*]+?)\*(?!\*)', r'<em>\1</em>', text)
    for idx, mhtml in enumerate(math_tokens):
        text = text.replace(f"@@MATH{idx}@@", mhtml)
    text = re.sub(
        r'\[(E\d{2}-[A-Z0-9]+|HW-[A-Z0-9-]+|PPT\d*-[A-Z0-9-]+|EX-[A-Z0-9-]+|LEC-[A-Z0-9-]+|SIM-[A-Z0-9-]+)\]',
        r'<span class="q-badge">\1</span>',
        text,
    )
    return text


def md_to_html_with_toc(md_text: str, svgs: dict):
    lines = md_text.splitlines()
    out, toc = [], []
    sec_id, i, n = 0, 0, len(lines)

    while i < n:
        stripped = lines[i].strip()
        m_svg = re.match(r'^<!--\s*SVG:([A-Z0-9_]+)\s*-->$', stripped)
        if m_svg:
            key = m_svg.group(1)
            if key in svgs:
                out.append(svgs[key])
            i += 1
            continue
        if not stripped:
            i += 1
            continue
        if re.match(r'^---+$', stripped):
            out.append('<hr/>')
            i += 1
            continue
        if stripped.startswith('$$'):
            if stripped.endswith('$$') and len(stripped) > 4:
                out.append(f'<div class="math-block">{latex_to_html(stripped[2:-2])}</div>')
                i += 1
                continue
            buf = [stripped[2:]]
            i += 1
            while i < n and not lines[i].strip().endswith('$$'):
                buf.append(lines[i])
                i += 1
            if i < n:
                buf.append(lines[i].strip()[:-2])
                i += 1
            out.append(f'<div class="math-block">{latex_to_html(" ".join(buf))}</div>')
            continue
        if stripped.startswith('```'):
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith('```'):
                buf.append(html.escape(lines[i]))
                i += 1
            i += 1
            out.append('<pre class="code-box">' + "\n".join(buf) + '</pre>')
            continue

        m_h = re.match(r'^(#{1,6})\s+(.*)$', stripped)
        if m_h:
            level = len(m_h.group(1))
            title_raw = m_h.group(2).strip()
            sec_id += 1
            hid = f"sec-{sec_id}"
            if level <= 3:
                toc.append((level, hid, title_raw))
            cls = ""
            if level == 1 and ("第" in title_raw and "章" in title_raw):
                cls = ' class="chapter-title"'
            elif ("📝" in title_raw or "练习" in title_raw) and level >= 4:
                cls = ' class="question-head"'
            elif ("📐" in title_raw or "公式" in title_raw) and level >= 4:
                cls = ' class="formula-head"'
            elif ("💡" in title_raw or "白话" in title_raw) and level >= 4:
                cls = ' class="tip-head"'
            elif ("📊" in title_raw or "作图" in title_raw) and level >= 4:
                cls = ' class="graph-head"'
            out.append(f'<h{level} id="{hid}"{cls}>{format_inline(title_raw)}</h{level}>')
            i += 1
            continue

        if stripped.startswith('>'):
            bq_lines = []
            while i < n and lines[i].strip().startswith('>'):
                bq_lines.append(re.sub(r'^>\s?', '', lines[i].strip()))
                i += 1
            joined = "\n".join(bq_lines)
            cls = "callout-info"
            if "🔴" in joined or ("老师" in joined and ("强调" in joined or "必考" in joined)):
                cls = "callout-red"
            elif "📐" in joined or "必考公式" in joined:
                cls = "callout-formula"
            elif "📊" in joined or "作图" in joined:
                cls = "callout-graph"
            elif "📝" in joined or "真题" in joined:
                cls = "callout-exam"
            elif "💡" in joined or "白话" in joined or "直觉" in joined:
                cls = "callout-tip"
            elif "⚪" in joined or "略看" in joined:
                cls = "callout-muted"
            inner_html = "<br/>".join(format_inline(x) for x in bq_lines if x != "")
            out.append(f'<blockquote class="{cls}">{inner_html}</blockquote>')
            continue

        if '|' in stripped and i + 1 < n and re.match(r'^\|?[\s:|-]+\|[\s:|-]*$', lines[i + 1].strip()):
            tbl_lines = []
            while i < n and '|' in lines[i].strip():
                tbl_lines.append(lines[i].strip())
                i += 1

            def parse_row(r):
                r = r.strip()
                if r.startswith('|'): r = r[1:]
                if r.endswith('|'): r = r[:-1]
                cells, cur, in_math, idx_c = [], [], False, 0
                while idx_c < len(r):
                    if r[idx_c:idx_c + 2] == '$$' and (idx_c == 0 or r[idx_c - 1] != '\\'):
                        in_math = not in_math
                        cur.append('$$')
                        idx_c += 2
                        continue
                    ch = r[idx_c]
                    if ch == '$' and (idx_c == 0 or r[idx_c - 1] != '\\'):
                        in_math = not in_math
                        cur.append(ch)
                    elif ch == '|' and not in_math:
                        cells.append(''.join(cur).strip())
                        cur = []
                    else:
                        cur.append(ch)
                    idx_c += 1
                cells.append(''.join(cur).strip())
                return cells

            headers = parse_row(tbl_lines[0])
            rows = [parse_row(r) for r in tbl_lines[2:]]
            thtml = ['<div class="table-wrap"><table><thead><tr>'] + [f'<th>{format_inline(h)}</th>' for h in headers] + ['</tr></thead><tbody>']
            for row in rows:
                thtml.append('<tr>' + "".join(f'<td>{format_inline(row[j] if j < len(row) else "")}</td>' for j in range(len(headers))) + '</tr>')
            thtml.append('</tbody></table></div>')
            out.append("".join(thtml))
            continue

        if re.match(r'^([-*•·]|(\d+[.、]))\s+', stripped):
            m_ol = re.match(r'^(\d+)[.、]\s+', stripped)
            if m_ol:
                ol_items = []
                while i < n:
                    st = lines[i].strip()
                    if not st: break
                    m_cur = re.match(r'^(\d+)[.、]\s+(.*)$', st)
                    if m_cur:
                        ol_items.append((int(m_cur.group(1)), m_cur.group(2)))
                        i += 1
                    elif st.startswith(('$$', '#', '>', '<!--')) or re.match(r'^[-*•·]\s+', st):
                        break
                    elif ol_items:
                        ol_items[-1] = (ol_items[-1][0], ol_items[-1][1] + ' ' + st)
                        i += 1
                    else:
                        break
                out.append('<div class="ol-list">' + "".join(f'<div class="ol-item"><span class="ol-num">{num}.</span> {format_inline(txt)}</div>' for num, txt in ol_items) + '</div>')
                continue
            items = []
            while i < n:
                st = lines[i].strip()
                if not st: break
                if re.match(r'^[-*•·]\s+', st):
                    items.append(re.sub(r'^[-*•·]\s+', '', st))
                    i += 1
                elif st.startswith(('$$', '#', '>', '<!--')) or re.match(r'^\d+[.、]\s+', st):
                    break
                elif items:
                    items[-1] += ' ' + st
                    i += 1
                else:
                    break
            out.append('<ul>' + "".join(f'<li>{format_inline(it)}</li>' for it in items) + '</ul>')
            continue

        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith(('#', '>', '$$', '```', '<!--')) or re.match(r'^---+$', nxt)
                    or re.match(r'^([-*•·]|\d+[.、])\s+', nxt)
                    or ('|' in nxt and i + 1 < n and re.match(r'^\|?[\s:|-]+\|', lines[i + 1].strip()))):
                break
            para_lines.append(nxt)
            i += 1
        out.append(f'<p>{format_inline(" ".join(para_lines))}</p>')

    return "\n".join(out), toc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--md", required=True)
    p.add_argument("--html", required=True)
    p.add_argument("--pdf", default=None)
    p.add_argument("--title", default="期末终极复习宝典")
    p.add_argument("--subtitle", default="全量教材 × 课堂重点 × 真题全覆盖")
    p.add_argument("--svg-json", default=None, help="Optional JSON mapping SVG key -> raw SVG HTML string.")
    p.add_argument("--mode", choices=["passguide", "openbook"], default="passguide")
    args = p.parse_args()

    svgs = json.loads(Path(args.svg_json).read_text(encoding="utf-8")) if args.svg_json else {}
    md_text = Path(args.md).read_text(encoding="utf-8")
    body_html, toc = md_to_html_with_toc(md_text, svgs)
    toc_html = "\n".join(f'<a class="toc-l{lvl}" href="#{hid}">{html.escape(re.sub(r"[*`]", "", t))}</a>' for lvl, hid, t in toc)

    font_size = "13.5px" if args.mode == "openbook" else "15px"
    print_font = "9.5pt" if args.mode == "openbook" else "10.5pt"
    search_box = '<input id="toc-search" type="search" placeholder="🔍 开卷Ctrl+F / 搜索章节..." oninput="filterToc(this.value)" style="width:100%;padding:6px 8px;margin-bottom:10px;border-radius:6px;border:1px solid #334155;background:#1e293b;color:#f8fafc;font-size:12px;">' if args.mode == "openbook" else ""
    search_js = """<script>
function filterToc(q){q=q.trim().toLowerCase();document.querySelectorAll('.sidebar a').forEach(a=>{a.style.display=!q||a.textContent.toLowerCase().includes(q)?'block':'none';});}
</script>""" if args.mode == "openbook" else ""

    css = f"""
    @page {{
      size: A4; margin: 16mm 14mm 16mm 14mm;
      @top-left {{ content: "{html.escape(args.title)}"; font-size: 8.5pt; color: #64748b; font-family: "PingFang SC", "Hiragino Sans GB", sans-serif; }}
      @top-right {{ content: "{html.escape(args.subtitle)}"; font-size: 8.5pt; color: #64748b; font-family: "PingFang SC", "Hiragino Sans GB", sans-serif; }}
      @bottom-center {{ content: "第 " counter(page) " 页 / 共 " counter(pages) " 页"; font-size: 8.5pt; color: #64748b; font-family: "PingFang SC", "Hiragino Sans GB", sans-serif; }}
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif; color: #1e293b; background: #f8fafc; line-height: 1.68; font-size: {font_size}; }}
    .layout {{ display: flex; max-width: 1400px; margin: 0 auto; }}
    .sidebar {{ width: 300px; flex-shrink: 0; position: sticky; top: 0; height: 100vh; overflow-y: auto; background: #0f172a; color: #e2e8f0; padding: 16px 14px; }}
    .sidebar h3 {{ margin: 0 0 10px; font-size: 14.5px; color: #38bdf8; border-bottom: 1px solid #334155; padding-bottom: 8px; }}
    .sidebar a {{ display: block; text-decoration: none; color: #cbd5e1; padding: 3px 6px; border-radius: 5px; font-size: 12.5px; }}
    .sidebar a:hover {{ background: #1e293b; color: #fff; }}
    .sidebar a.toc-l1 {{ font-weight: 700; color: #f8fafc; margin-top: 8px; font-size: 13.5px; }}
    .sidebar a.toc-l2 {{ padding-left: 14px; color: #93c5fd; }}
    .sidebar a.toc-l3 {{ padding-left: 24px; color: #94a3b8; font-size: 12px; }}
    .main {{ flex: 1; background: #fff; padding: 32px 44px; max-width: 1040px; }}
    h1 {{ font-size: 24px; color: #0f172a; border-bottom: 3px solid #2563eb; padding-bottom: 8px; }}
    h1.chapter-title {{ background: linear-gradient(135deg, #1e3a8a, #2563eb); color: #fff; padding: 14px 18px; border-radius: 10px; border-bottom: none; page-break-before: always; }}
    h2 {{ font-size: 19px; color: #1e3a8a; border-left: 5px solid #2563eb; padding: 5px 12px; background: #eff6ff; border-radius: 0 6px 6px 0; }}
    h3 {{ font-size: 16.5px; color: #0f172a; border-bottom: 1px dashed #cbd5e1; padding-bottom: 4px; }}
    h4.question-head {{ background: #ecfdf5; border-left: 4px solid #059669; padding: 6px 12px; color: #065f46; }}
    h4.formula-head {{ background: #eff6ff; border-left: 4px solid #2563eb; padding: 6px 12px; color: #1e40af; }}
    h5.tip-head, h4.tip-head {{ background: #fffbeb; border-left: 4px solid #d97706; padding: 5px 10px; color: #92400e; }}
    h5.graph-head, h4.graph-head {{ background: #f5f3ff; border-left: 4px solid #7c3aed; padding: 5px 10px; color: #5b21b6; }}
    .ol-list {{ margin: 8px 0 12px 0; }}
    .ol-item {{ margin: 4px 0; padding-left: 1.75em; text-indent: -1.45em; }}
    .ol-num {{ font-weight: 700; color: #1e3a8a; display: inline-block; min-width: 1.45em; text-indent: 0; }}
    .math {{ font-family: "Times New Roman", "Songti SC", Georgia, serif; }}
    .math-block {{ background: #f0f7ff; border: 1.5px solid #93c5fd; border-left: 5px solid #2563eb; border-radius: 8px; padding: 10px 14px; margin: 10px 0; text-align: center; break-inside: avoid; }}
    .math-inline-block {{ background: #f0f7ff; border-radius: 5px; padding: 3px 7px; margin: 3px 0; display: inline-block; }}
    .frac {{ display: inline-table; vertical-align: middle; text-align: center; margin: 0 3px; font-size: 0.92em; line-height: 1.15; border-collapse: collapse; }}
    .frac .num {{ display: table-row; border-bottom: 1.2px solid #0f172a; }}
    .frac .den {{ display: table-row; }}
    blockquote {{ margin: 10px 0; padding: 10px 14px; border-radius: 8px; border-left: 5px solid #64748b; background: #f8fafc; break-inside: avoid; }}
    blockquote.callout-red {{ background: #fef2f2; border: 1px solid #fecaca; border-left: 5px solid #dc2626; color: #7f1d1d; }}
    blockquote.callout-formula {{ background: #eff6ff; border: 1px solid #bfdbfe; border-left: 5px solid #2563eb; color: #1e3a8a; }}
    blockquote.callout-graph {{ background: #f5f3ff; border: 1px solid #ddd6fe; border-left: 5px solid #7c3aed; color: #4c1d95; }}
    blockquote.callout-exam {{ background: #ecfdf5; border: 1px solid #a7f3d0; border-left: 5px solid #059669; color: #064e3b; }}
    blockquote.callout-tip {{ background: #fffbeb; border: 1px solid #fde68a; border-left: 5px solid #d97706; color: #78350f; }}
    .q-badge {{ display: inline-block; background: #059669; color: #fff; font-size: 11px; font-weight: 700; padding: 1px 6px; border-radius: 4px; font-family: ui-monospace, monospace; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin: 10px 0; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 6px 9px; text-align: left; vertical-align: top; }}
    th {{ background: #f1f5f9; font-weight: 700; }}
    figure.svg-fig {{ margin: 12px 0; text-align: center; break-inside: avoid; background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 10px; }}
    figure.svg-fig figcaption {{ font-size: 12px; color: #475569; margin-top: 6px; }}
    @media print {{
      body {{ background: #fff; font-size: {print_font}; line-height: 1.52; }}
      .layout {{ display: block; }}
      .sidebar {{ display: none; }}
      .main {{ max-width: 100%; padding: 0; }}
      h1.chapter-title {{ page-break-before: always; }}
      h2, h3, h4 {{ break-after: avoid; }}
      tr {{ break-inside: avoid; }}
    }}
    """

    full_html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{html.escape(args.title)}</title><style>{css}</style></head>
<body><div class="layout"><aside class="sidebar"><h3>📚 目录导航</h3>{search_box}{toc_html}</aside>
<main class="main">{body_html}</main></div>{search_js}</body></html>"""

    Path(args.html).write_text(full_html, encoding="utf-8")
    print(f"[OK] HTML written: {args.html} ({len(full_html)} chars)")

    if args.pdf:
        pdf_abs = str(Path(args.pdf).resolve())
        html_abs = Path(args.html).resolve()
        weasy = shutil.which("weasyprint") or next(
            (p for p in ("/opt/homebrew/bin/weasyprint", "/usr/local/bin/weasyprint") if os.path.exists(p)),
            None,
        )
        if weasy:
            subprocess.run([weasy, str(html_abs), pdf_abs], check=True)
            print(f"[OK] PDF written via weasyprint: {pdf_abs} ({os.path.getsize(pdf_abs)} bytes)")
        else:
            prog_files = os.environ.get("ProgramFiles", r"C:\Program Files")
            prog_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
            local_app = os.environ.get("LOCALAPPDATA", "")
            browser = next(
                (
                    b
                    for b in [
                        shutil.which("google-chrome"),
                        shutil.which("chromium"),
                        shutil.which("chromium-browser"),
                        shutil.which("msedge"),
                        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                        "/Applications/Chromium.app/Contents/MacOS/Chromium",
                        rf"{prog_files}\Google\Chrome\Application\chrome.exe",
                        rf"{prog_x86}\Google\Chrome\Application\chrome.exe",
                        rf"{local_app}\Google\Chrome\Application\chrome.exe",
                        rf"{prog_files}\Microsoft\Edge\Application\msedge.exe",
                        rf"{prog_x86}\Microsoft\Edge\Application\msedge.exe",
                    ]
                    if b and os.path.exists(b)
                ),
                None,
            )
            if not browser:
                raise SystemExit(
                    "[ERROR] No PDF renderer found (weasyprint or Chrome/Edge/Chromium). "
                    "HTML was still written; install weasyprint or Chrome/Edge to export PDF."
                )
            subprocess.run(
                [
                    browser,
                    "--headless",
                    "--disable-gpu",
                    "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf_abs}",
                    html_abs.as_uri(),
                ],
                check=True,
            )
            print(f"[OK] PDF written via headless browser: {pdf_abs} ({os.path.getsize(pdf_abs)} bytes)")


if __name__ == "__main__":
    main()
