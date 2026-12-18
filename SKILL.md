---
name: ultimate-exam-guide
description: >-
  一键导出终极复习宝典：接收用户提供的大学课程全套期末资料（必选三大件：原课本、原PPT课件、历年真题；推荐加分项：复习课录音、题库/课后题/日常作业、板书照片与重点笔记），先校验资料齐全并主动询问制作模式——「开卷自查版」「一键通关版」「沉浸刷题版（强推交互刷题HTML网站+多套原创仿真模拟卷）」——再通过全量OCR/音频转录/公式提取、100%囊括所有题目并导出高质量PDF或离线交互HTML宝典。当用户说“一键导出终极复习宝典”、要求整理期末复习全书、制作开卷速查/零基础通关资料或交互刷题网站时触发。
metadata:
  display_name: 一键导出终极复习宝典
  category: education_exam_prep
  triggers:
    - 一键导出终极复习宝典
    - 终极复习宝典
    - 期末复习资料
    - 开卷自查版
    - 一键通关版
    - 沉浸刷题版
    - 刷题网站
---

# 一键导出终极复习宝典

本 Skill 将课程文件夹中的多模态原始资料（扫描/电子课本、PPT 课件、历年真题、复习录音、题库/课后题/作业、板书照片与重点笔记）**无损全量提取**，绝不缺斤少两，并按用户选定的模式一键生成可打印 PDF 或离线交互 HTML 宝典。

---

## Phase 0：资料盘点与“必选三大件”强校验

拿到用户课程目录后，**第一步**先运行盘点脚本（仅扫描，不修改原文件）：

```bash
python3 ~/.gemini/config/skills/ultimate-exam-guide/scripts/extract_materials.py \
  --course-dir "<课程文件夹绝对路径>" --dry-run
```

检查以下 6 类资料的识别结果（若自动分类遗漏，人工补查文件列表确认）：
- **【必选三大件 · 缺一不可】**：
  1. **原课本**（文字版或扫描版 PDF/电子书）
  2. **原 PPT 课件**（`.ppt` / `.pptx` / `.key` / 课件 PDF）
  3. **历年真题**（期末/期中试卷 `.pdf` / `.docx` / 图片）
  > ⚠️ **缺失拦截**：若以上三项缺少任意一项，**立即告知用户具体缺哪一项并请其补齐**（除非用户明确指示继续使用替代品，否则不得缺项硬编）。
- **【推荐加分三件 · 有则必须 100% 吃透】**：
  4. **老师期末复习课录音**（`.m4a` / `.mp3` / `.wav` 等）
  5. **题库 / 课上或课后练习题 / 日常布置作业**
  6. **上课拍的板书照片 & 老师强调的重点笔记**

---

## Phase 1：强制前置询问（动手写内容前必须调用 `ask_question`）

在完成资料盘点、**尚未开始大规模撰写前**，**必须**主动使用 `ask_question` 向用户确认以下两项选择（并将识别到的资料清单摘要先展示给用户）：

1. **请问本次要制作哪种模式的《终极复习宝典》？**
   - `一键通关版（推荐闭卷/零基础）`：按原课本脉络精讲，核心公式与老师划重点置顶，每个知识点通俗白话讲透并紧跟若干真题+保姆级答案，力求零基础全部学完看懂。
   - `开卷自查版（推荐开卷考试）`：不废话推导，按课本逻辑与试卷题型双轨全堆叠，配 A–Z 术语速查表、直接可抄写的加粗采分点答案与通用计算模板，考场 3 秒定位。
   - `沉浸刷题版（推荐冲刺刷题，强推交互 HTML 网站）`：不做长篇教材说教，把文件夹 100% 题目 + AI 按历年规律原创命制的 ≥3 套高仿真模拟卷打包为离线交互刷题网站，支持作答、判分/采分点自评、看解析与错题本。
2. **请问需要导出哪种交付格式？**
   - `PDF + 离线交互 HTML 双版本（推荐）`
   - `仅离线交互 HTML 文件`（若上一题选「沉浸刷题版」，明确向用户推荐此项或双版本）
   - `仅可打印排版 PDF`

---

## Phase 2：全量无损资料提取与题库统一入库

1. **运行全量预处理**：
   ```bash
   python3 ~/.gemini/config/skills/ultimate-exam-guide/scripts/extract_materials.py \
     --course-dir "<课程文件夹>" --work-dir "<课程文件夹>/_提取中间数据"
   ```
2. **扫描版课本高精度 OCR**（若 `materials_manifest.json` 提示 `needs_ocr: true`）：
   - 编译并运行 macOS Apple Vision OCR（自动处理坐标系倒序分行，支持中英混排与公式符号）：
     ```bash
     swiftc -O -framework Vision -framework AppKit -framework CoreGraphics \
       ~/.gemini/config/skills/ultimate-exam-guide/scripts/vision_ocr.swift \
       -o "<work_dir>/vision_ocr"
     "<work_dir>/vision_ocr" "<extracted_pages_dir>" "<work_dir>/textbook_ocr_pages.json"
     ```
   - 立即读取目录页（TOC），按原书**真实章节页码**拆分为 `chXX_raw.txt`，切勿臆测章节号。
3. **老师复习课录音高质量转录**（若有 `audio`）：
   - `extract_materials.py` 已将长音频无损切分为 10 分钟 `.m4a` 分段（`aud_X_seg_XX.m4a`）。
   - **优先并行派发 subagent 调用 `read_file` 直接听取并精校转录每一段音频**（原生多模态听音可避免本地小模型把专业术语听成同音错字），补充累计时间戳 `[HH:MM:SS]`、纠正术语、用 `🔴【老师着重强调】` 标出必考/预警/课后题号、用 `⚪【老师提示略看】` 标出低频项，汇总成 `teacher_emphasis_map.json`。
4. **板书照片与重点笔记提取**（若有 `board_notes`）：
   - 图片类板书直接用 `read_file` 逐张识图提取公式、草图与老师手写重点，并入 `teacher_emphasis_map.json`；文字/讲义类笔记完整提取并核对。
5. **100% 全量题库入库与数学验算**：
   - 逐份核对提取出的所有真题（含 Word `.docx` 中 `<m:oMath>` 公式标签）、PPT 课堂例题、题库、课后思考题与日常作业，建立统一清单 `<work_dir>/all_questions_inventory.json`（每题分配唯一 ID，如 `[E20-MC1]`、`[HW-CH11-6]`、`[PPT2-CPI]`）。
   - **计算题铁律**：所有数值计算题与方程推导必须编写临时 Python 脚本独立验算，确保数字与步骤 100% 准确（发现原卷参数瑕疵时保留原题答案并加注说明）。

---

## Phase 3：按所选模式加载蓝图并深度生产

**渐进式加载**：仅读取用户所选模式对应的参考文档并严格照其结构执行：
- 选 **开卷自查版** → 读取 [mode-a-openbook.md](./references/mode-a-openbook.md)
- 选 **一键通关版** → 读取 [mode-b-passguide.md](./references/mode-b-passguide.md)
- 选 **沉浸刷题版** → 读取 [mode-c-quizapp.md](./references/mode-c-quizapp.md)

**防缩水铁律**：
- 教材章节多或题库大时，**务必使用并行 `invoke_subagent` 按章/按套卷分波次撰写**，最后拼接总稿；禁止因篇幅长而偷工减料、跳过知识点或省略题干/解析。
- 涉及核心曲线图/原理图时，制作清晰的内嵌矢量 SVG（通过 `<!-- SVG:KEY -->` 占位符注入）。

---

## Phase 4：编译导出 HTML 与 PDF

- **模式 A（开卷自查版）与 模式 B（一键通关版）**：
  使用 [md_to_html_pdf.py](./scripts/md_to_html_pdf.py) 将最终 Markdown 编译为离线 HTML（含侧栏目录、离线上下标/分数线公式、彩色重点框、矢量 SVG）和 WeasyPrint 精排 PDF：
  ```bash
  python3 ~/.gemini/config/skills/ultimate-exam-guide/scripts/md_to_html_pdf.py \
    --md "<最终.md>" --html "<最终.html>" --pdf "<最终.pdf>" \
    --title "<课程名终极复习宝典>" --svg-json "<work_dir>/svgs.json" \
    --mode <openbook|passguide>
  ```
- **模式 C（沉浸刷题版）**：
  按 [mode-c-quizapp.md](./references/mode-c-quizapp.md) 构建单文件离线交互刷题网站 HTML（内嵌 100% 真题题库 + ≥3 套原创仿真模拟卷），若用户同时需要 PDF 则额外生成可打印刷题本与解析本 PDF。

---

## Phase 5：全自动质检与视觉验收（交付前必跑）

1. **100% 题目覆盖率 + HTML/LaTeX 零残留核验**：
   ```bash
   python3 ~/.gemini/config/skills/ultimate-exam-guide/scripts/audit_coverage.py \
     --inventory "<work_dir>/all_questions_inventory.json" \
     --target "<最终主文件>" --html "<最终.html>" \
     --pdf "<最终.pdf>" --preview-dir "<work_dir>/qa_previews"
   ```
   确认输出 `Missing: 0`、`Unreplaced SVG markers: 0`、`Stray LaTeX commands: []`、`Stray $ tokens: 0`。
2. **视觉/交互验收**：
   - 若生成了 PDF：必须用 `read_file` 查看 `qa_previews/*.png` 至少 4–5 张代表页（卷首/公式/SVG图/计算题/附录），检查无乱码、无 SVG 标签遮挡、无异常空白页后方可交付。
   - 若生成了交互刷题 HTML：用 Node/Python 校验内嵌 JSON 与 `<script>` 语法无误，确保离线可用。
3. **最终回复**：用清晰列表和可点击 `file://` 链接向用户呈现全部导出产物与核验统计。
