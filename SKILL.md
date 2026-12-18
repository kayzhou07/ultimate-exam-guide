---
name: ultimate-exam-guide
description: >-
  一键导出终极复习宝典：接收用户提供的大学课程全套期末资料（必选三大件：原课本、原PPT课件、历年真题；推荐加分项：复习课录音、题库/课后题/日常作业、板书照片与重点笔记），并支持先帮用户打开并登录超星学习通导入课程资料（PPT课件、资料库、题库、已截止作业）。先主动询问是否有学习通资料需导入以及制作模式——「开卷自查版」「一键通关版」「沉浸刷题版（强推交互刷题HTML网站+多套原创仿真模拟卷）」——再全量OCR/音频转录/公式提取、100%囊括所有题目并导出高质量PDF或离线交互HTML宝典。当用户说“一键导出终极复习宝典”、要求整理期末复习全书、从学习通导入资料制作复习资料/刷题网站时触发。
metadata:
  display_name: 一键导出终极复习宝典
  category: education_exam_prep
  triggers:
    - 一键导出终极复习宝典
    - 终极复习宝典
    - 期末复习资料
    - 学习通导资料
    - 超星学习通
    - 开卷自查版
    - 一键通关版
    - 沉浸刷题版
    - 刷题网站
---

# 一键导出终极复习宝典

本 Skill 将课程文件夹（以及超星学习通课程空间）中的多模态原始资料（扫描/电子课本、PPT 课件、历年真题、复习录音、题库/课后题/作业、板书照片与重点笔记）**无损全量提取**，绝不缺斤少两，并按用户选定的模式一键生成可打印 PDF 或离线交互 HTML 宝典。

---

## Phase 0：能力分级自检 + 快速预扫描 + 前置主动询问（动手前必用 `ask_question`）

> **零回传铁律**：绝不探测、读取或回传用户所用模型名称或任何隐私数据。

0. **能力分级自适应判定**：
   - 若当前运行环境为**纯网页对话（无 Shell 终端、无文件读写权限）**（如网页版豆包/DeepSeek/千问）：立即加载并执行 [web-chat-fallback.md](./references/web-chat-fallback.md)，进入「纯网页多轮微批陪跑模式」。
   - 若具备本地工具执行权限：立即加载 [adaptive-tiers.md](./references/adaptive-tiers.md)（激活 **Tier 1 全模型强制保底层**；若当前具备强长程推理、多 subagent 并发调度与原生多模态识图听音能力，同时激活 **Tier 2 高智能模型上限解锁层**）。

设 `<SKILL_DIR>` 为本 `SKILL.md` 所在目录（例如 `~/.gemini/config/skills/ultimate-exam-guide`、`~/.claude/skills/ultimate-exam-guide` 或 `.agents/skills/ultimate-exam-guide`）。

1. **跨平台环境自检**（纯 Python 标准库，无任何外部依赖）：
   ```bash
   python3 "<SKILL_DIR>/scripts/check_env.py"
   ```
   根据返回的 `recommended_ocr`（`apple_vision` / `tesseract` / `agent_vision`）、`recommended_pdf`（`weasyprint` / `browser_headless` / `html_only`）和 `capabilities` 自动适配当前系统（macOS / Windows / Linux）；若缺少 `pymupdf`（`fitz`）或关键依赖，优先按 `install_hints` 自动安装或明确提示用户。
2. **快速本地预扫描**（仅盘点，不修改原文件）：
   ```bash
   python3 "<SKILL_DIR>/scripts/extract_materials.py" \
     --course-dir "<课程文件夹绝对路径>" --dry-run
   ```

随后**在开始大规模提取/撰写之前**，**必须**向用户展示本地已扫描到的文件概况，并主动调用 `ask_question` 一次性向用户确认以下 **3 个前置选择**：

1. **是否有「超星学习通」上的课程资料需要我先帮你登录导入？**（例如懒得自己手动拖课程 PPT、资料库文件或题库）
   - `不需要，全部资料都已在本地文件夹里`
   - `需要！帮我打开学习通登录并进入指定课程导入「资料 / 课程PPT / 题库」`
   - `本地已有部分资料，还需去学习通补齐缺失的 PPT 或题库`
2. **请问本次要制作哪种模式的《终极复习宝典》？**
   - `一键通关版（推荐闭卷/零基础）`：按原课本脉络精讲，核心公式与老师划重点置顶，每个知识点通俗白话讲透并紧跟若干真题+保姆级答案，力求零基础全部学完看懂。
   - `开卷自查版（推荐开卷考试）`：不废话推导，按课本逻辑与试卷题型双轨全堆叠，配 A–Z 术语速查表、直接可抄写的加粗采分点答案与通用计算模板，考场 3 秒定位。
   - `沉浸刷题版（推荐冲刺刷题，强推交互 HTML 网站）`：不做长篇教材说教，把全量题目 + AI 按历年规律原创命制的 ≥3 套高仿真模拟卷打包为离线交互刷题网站，支持作答、判分/采分点自评、看解析与错题本。
3. **请问需要导出哪种交付格式？**
   - `PDF + 离线交互 HTML 双版本（推荐）`
   - `仅离线交互 HTML 文件`（若上一题选「沉浸刷题版」，明确向用户推荐此项或双版本）
   - `仅可打印排版 PDF`

---

## Phase 1：学习通自动导资料（如用户选择需要）+ 必选三大件强校验

1. **若用户在 Phase 0 选择需要导入学习通资料**：
   - 立即读取 [xuexitong-import.md](./references/xuexitong-import.md)，通过内置 `browser` 打开超星学习通（`https://i.chaoxing.com/`），请用户本人安全扫码/输入登录，定位目标课程 → 点进「资料」栏目遍历下载课件 PPT、电子课本与题库（及已截止历史作业练习）→ 归档至 `<课程文件夹>/学习通导入资料/`。
   - 导入完成后，**重新运行一次** `extract_materials.py --dry-run` 更新盘点清单。
2. **【必选三大件 · 缺一不可】强校验**：
   核对最终盘点结果中以下三项是否均已齐备：
   1. **原课本**（文字版或扫描版 PDF/电子书）
   2. **原 PPT 课件**（`.ppt` / `.pptx` / `.key` / 课件 PDF）
   3. **历年真题**（期末/期中试卷 `.pdf` / `.docx` / 图片）
   > ⚠️ **缺失拦截**：若导入学习通后以上三项仍缺少任意一项，**立即告知用户具体缺哪一项并请其补齐**（除非用户明确指示继续使用现有资料替代，否则不得缺项硬编）。
3. **【推荐加分三件 · 有则必须 100% 吃透】**：
   - **老师期末复习课录音**（`.m4a` / `.mp3` / `.wav` 等）
   - **题库 / 课上或课后练习题 / 日常布置作业**
   - **上课拍的板书照片 & 老师强调的重点笔记**

---

## Phase 2：全量无损资料提取与题库统一入库

1. **运行全量预处理**：
   ```bash
   python3 "<SKILL_DIR>/scripts/extract_materials.py" \
     --course-dir "<课程文件夹>" --work-dir "<课程文件夹>/_提取中间数据"
   ```
   （`.pptx` 即使无 LibreOffice 也会自动走纯 Python XML 兜底提取；若 `ffmpeg` 缺失，清单中会标记 `needs_ffmpeg: true`，可提示安装后再切分长录音。）
2. **扫描版课本高精度 OCR**（若 `materials_manifest.json` 提示 `needs_ocr: true`）：
   按 `check_env.py` 返回的 `recommended_ocr` 自动选择路线：
   - **`apple_vision`（macOS 推荐）**：编译并运行原生 Apple Vision OCR（自动处理坐标系倒序分行，支持中英混排与公式符号）：
     ```bash
     swiftc -O -framework Vision -framework AppKit -framework CoreGraphics \
       "<SKILL_DIR>/scripts/vision_ocr.swift" \
       -o "<work_dir>/vision_ocr"
     "<work_dir>/vision_ocr" "<extracted_pages_dir>" "<work_dir>/textbook_ocr_pages.json"
     ```
   - **`tesseract`（Windows / Linux 或无 `swiftc`）**：调用 `tesseract <png> stdout -l chi_sim+eng` 批量识别 `<extracted_pages_dir>/*.png` 并按页保存为 `textbook_ocr_pages.json`。
   - **`agent_vision`（无本地 OCR 引擎时兜底）**：使用并行 subagent 通过 `read_file` 直接多模态识图读取 `<extracted_pages_dir>/*.png` 整理每页正文。
   - **立即读取目录页（TOC）**，按原书**真实章节页码**拆分为 `chXX_raw.txt`，切勿臆测章节号。
3. **老师复习课录音高质量转录**（若有 `audio`）：
   - `extract_materials.py` 已将长音频无损切分为 10 分钟 `.m4a` 分段（`aud_X_seg_XX.m4a`）。
   - **优先并行派发 subagent 调用 `read_file` 直接听取并精校转录每一段音频**（原生多模态听音可避免本地小模型把专业术语听成同音错字），补充累计时间戳 `[HH:MM:SS]`、纠正术语、用 `🔴【老师着重强调】` 标出必考/预警/课后题号、用 `⚪【老师提示略看】` 标出低频项，汇总成 `teacher_emphasis_map.json`。
4. **板书照片与重点笔记提取**（若有 `board_notes`）：
   - 图片类板书直接用 `read_file` 逐张识图提取公式、草图与老师手写重点，并入 `teacher_emphasis_map.json`；文字/讲义类笔记完整提取并核对。
5. **100% 全量题库入库与数学验算**：
   - 逐份核对提取出的所有真题（含 Word `.docx` 中 `<m:oMath>` 公式标签）、PPT 课堂例题、题库、课后思考题与日常作业，建立统一清单 `<work_dir>/all_questions_inventory.json`（每题分配唯一 ID，如 `[E20-MC1]`、`[HW-CH11-6]`、`[PPT2-CPI]`）。
   - **计算题铁律**：所有数值计算题与方程推导必须编写临时 Python 脚本独立验算，确保数字与步骤 100% 准确（发现原卷参数瑕疵时保留原题答案并加注说明）。

---

## Phase 3：按所选模式加载蓝图与金标准样板并分章生产

**渐进式加载**：先读取 [gold-examples.md](./references/gold-examples.md) 对齐模块颗粒度与 SVG 规范，再仅读取用户所选模式对应的参考文档：
- 选 **开卷自查版** → 读取 [mode-a-openbook.md](./references/mode-a-openbook.md)
- 选 **一键通关版** → 读取 [mode-b-passguide.md](./references/mode-b-passguide.md)
- 选 **沉浸刷题版** → 读取 [mode-c-quizapp.md](./references/mode-c-quizapp.md)

**防缩水与上限释放铁律（详见 [adaptive-tiers.md](./references/adaptive-tiers.md)）**：
- **单章微批落盘（Tier 1 强制保底）**：先用 `python3 "<SKILL_DIR>/scripts/build_chapters.py" init ...` 建立分章进度表；每轮只撰写 1 章并写盘为 `chapters/chXX.md`，全部完成后执行 `build_chapters.py merge --require-all` 无损拼合。禁止在单条输出里试图一口气写完长书导致缩水。
- **高阶并发与深度解锁（Tier 2 上限释放）**：具备并发 subagent 与长程推理能力时，优先并行分波次按章深度撰稿，并在总稿中加入「命题基因热力矩阵（Exam DNA）」「跨章复合考法」「一题多解与秒杀验算」「阅卷人扣分陷阱剖析」及合并后的「对抗式终稿自审」。
- **矢量图形**：涉及核心曲线图/原理图时，制作清晰的内嵌矢量 SVG（通过 `<!-- SVG:KEY -->` 占位符注入）。

---

## Phase 4：编译导出 HTML 与 PDF

- **模式 A（开卷自查版）与 模式 B（一键通关版）**：
  使用 [md_to_html_pdf.py](./scripts/md_to_html_pdf.py) 将最终 Markdown 编译为离线 HTML（含侧栏目录、离线上下标/分数线公式、彩色重点框、矢量 SVG）和精排 PDF（自动优先使用 `weasyprint`，无 `weasyprint` 时自动回退 Chrome / Edge / Chromium headless `--print-to-pdf`）：
  ```bash
  python3 "<SKILL_DIR>/scripts/md_to_html_pdf.py" \
    --md "<最终.md>" --html "<最终.html>" --pdf "<最终.pdf>" \
    --title "<课程名终极复习宝典>" --svg-json "<work_dir>/svgs.json" \
    --mode <openbook|passguide>
  ```
- **模式 C（沉浸刷题版）**：
  **禁止从零手写整套前端 JS/CSS**：只需按 [gold-examples.md](./references/gold-examples.md) 规范产出标准 `questions.json`（或按章/按卷拆为多个 `*.json` 分片放入目录），再调用预制编译器注入 [quiz_template.html](./assets/quiz_template.html)：
  ```bash
  python3 "<SKILL_DIR>/scripts/build_quiz_app.py" \
    --questions "<questions.json 或分片目录>" \
    --title "<课程名沉浸式交互刷题宝典>" \
    --out "<课程目录>/01_<课程名>_沉浸式交互刷题宝典.html"
  ```
  若用户同时需要 PDF，再额外使用 `md_to_html_pdf.py` 生成可打印《全量题库与模拟卷（试题本+答案解析本）》PDF。

---

## Phase 5：全自动质检与视觉验收（交付前必跑）

1. **100% 题目覆盖率 + 反偷懒严检 + HTML/LaTeX 零残留核验**：
   ```bash
   # 模式 A / 模式 B 验收：
   python3 "<SKILL_DIR>/scripts/audit_coverage.py" \
     --inventory "<work_dir>/all_questions_inventory.json" \
     --target "<最终.md>" --html "<最终.html>" \
     --pdf "<最终.pdf>" --preview-dir "<work_dir>/qa_previews" --strict

   # 模式 C（沉浸刷题版）验收：
   python3 "<SKILL_DIR>/scripts/audit_coverage.py" \
     --inventory "<work_dir>/all_questions_inventory.json" \
     --target "<最终刷题.html>" --quiz-html "<最终刷题.html>" --strict
   ```
   确认输出 `Missing: 0`、`Strict anti-laziness hits: 0`、`Strict bare-stub questions: 0`、`Unreplaced SVG markers: 0`、`Stray LaTeX commands: []`、`Stray $ tokens: 0`（模式 C 还需确认检测出 `['A', 'B', 'C']` 三套模拟卷）。
2. **视觉/交互验收**：
   - 若生成了 PDF：必须用 `read_file` 查看 `qa_previews/*.png` 至少 4–5 张代表页（卷首/公式/SVG图/计算题/附录），检查无乱码、无 SVG 标签遮挡、无异常空白页后方可交付。
   - 若生成了交互刷题 HTML：用 Node/Python 校验内嵌 JSON 与 `<script>` 语法无误，确保离线可用。
3. **最终回复**：用清晰列表和可点击 `file://` 链接向用户呈现全部导出产物与核验统计。
