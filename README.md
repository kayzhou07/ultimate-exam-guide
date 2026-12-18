# 🔥 一键导出终极复习宝典（`ultimate-exam-guide`）

> **大学生期末自救指南｜AI Agent Skill**  
> 考前资料散成一团、懒得去学习通一页页拖 PPT、扫描课本看不清、老师录音两小时来不及听？把本地资料放进文件夹（**还能让 AI 帮你登录学习通自动找课、进「资料」栏拉取课程 PPT 和题库**），**无损全量提取 + 100% 囊括全部真题**，一键导出 **PDF / 离线交互 HTML 终极复习宝典**！

---

## ⚡ 最浅显用法：不会敲命令也能 10 秒上手

**不需要懂代码、不用自己配环境！** 把这门课已有的本地资料放进一个文件夹并打开（如果 PPT 和题库还在超星学习通里懒得下载也没关系！），然后**直接复制下面任意一段话发给你的 AI Agent**（Antigravity / Claude Code / Cursor / Codex / Windsurf 等都可以）：

**① 极简版（直接丢链接即可）：**

```text
https://github.com/kayzhou07/ultimate-exam-guide
帮我用这个整理当前文件夹的期末复习资料
```

**② 明确版（指定科目与学习通需求）：**

```text
请帮我学习并安装这个 GitHub 仓库里的 Skill：
https://github.com/kayzhou07/ultimate-exam-guide

安装好之后，立刻用「一键导出终极复习宝典」帮我整理当前文件夹的《XXX》期末复习资料（如果学习通里有资料，也一并问我并帮我登录导入，再问我要做哪一版、导出什么格式）。
```

> 🤖 **给 AI Agent 的自动接管协议（For AI Agents）**：  
> 当用户发送本仓库链接要求整理复习资料时，请先阅读 [`AGENTS.md`](./AGENTS.md) 与 [`SKILL.md`](./SKILL.md)，克隆/安装至你的全局或工作区技能目录后立即执行 `python3 <SKILL_DIR>/scripts/check_env.py`（环境自检）与 `extract_materials.py --dry-run`（资料盘点），并**务必先向用户询问 3 个前置问题**（① 是否需要登录超星学习通导入课程资料；② 选择「开卷自查版 / 一键通关版 / 沉浸刷题版」；③ 导出 PDF / 离线交互 HTML / 双版本），再开始全量生产与 `audit_coverage.py` 质检。

**发完上面这段话，接下来 AI 会自动完成：**
1. 自动克隆仓库装好 Skill（缺依赖也会顺便帮你装好或提示你）；
2. **主动询问你**是否有**超星学习通**上的资料需要导入——如果选需要，AI 会打开学习通网页让你**自己安全扫码登录**，然后自动找到这门课、点进「资料」栏目帮你把课程 PPT、题库全拖下来；
3. 核对「原课本、原 PPT、历年真题」三大件齐全后，**弹窗问你**要生成 **📖 开卷自查版** / **🚀 一键通关版** / **🎯 沉浸刷题版**，以及导出 **PDF / HTML / 双版本**；
4. 自动完成全书 OCR、录音转文字划重点、100% 真题入库与公式验算，直接把成品交到你文件夹里！

---

## 🎯 三种期末自救模式（运行前 AI 会先弹窗问你选哪一版）

| 模式 | 适合人群与考法 | 核心特点与产出 |
| :--- | :--- | :--- |
| **📖 开卷自查版** | **开卷考试**（只需快速定位照抄） | 不讲废话推导！**A–Z 拼音索引表** + **按课本脉络与试卷题型双轨全堆叠** + **加粗采分点标准答案** + 侧栏搜索 HTML / 紧凑 PDF，考场 **3 秒翻到直接抄**。 |
| **🚀 一键通关版** | **闭卷考试 / 零基础冲高分** | **零基础保姆级全书**！卷首符号字典 + 老师划重点总览 + 必考公式圣经 + 逐章「白话直觉 → 教材干货 → 公式卡片 → 作图矢量 SVG → 紧跟真题边学边练」，确保全学完且看懂。 |
| **🎯 沉浸刷题版** | **冲刺刷题 / 以战代练** | 跳过长篇说教，**强推生成单文件离线交互刷题网站（HTML）**：囊括 100% 文件夹原题 + **AI 原创 ≥3 套高仿真模拟卷**，支持限时模考、客观题自动判分、主观题**采分点勾选自评打分**与错题本。 |

---

## 📂 一、往课程文件夹里准备哪些资料？

把一门课的资料全放进同一个文件夹即可，AI 会先自动盘点：

- **【必选三大件 · 缺一不可】**
  1. **原课本**（电子版 PDF 或整本高清扫描版 PDF 均可，自动触发 OCR）
  2. **原 PPT 课件**（`.ppt` / `.pptx` / `.key` / 课件 PDF）
  3. **历年真题**（往年期中/期末 A 卷 B 卷，`.pdf` / `.docx` / 图片均可）
- **【推荐加分三件 · 有则 100% 吃透】**
  4. **老师期末复习课录音**（`.m4a` / `.mp3` / `.wav`，自动切片转录并提取「必考/预警/略看」）
  5. **题库 / 课后思考题 / 日常作业**
  6. **上课拍的板书照片 & 老师强调的重点笔记**

---

## ⚡ 二、30 秒安装方法

### 方式 1：全局安装（推荐，所有课程目录都能直接触发）

```bash
git clone https://github.com/kayzhou07/ultimate-exam-guide.git ~/.gemini/config/skills/ultimate-exam-guide
```

### 方式 2：单项目/工作区安装

把本仓库克隆或复制到你课程目录的 `.agents/skills/ultimate-exam-guide` 下即可。

---

## 🛠️ 三、跨平台环境说明（macOS / Windows / Linux 通用）

运行前 AI 会先执行 `scripts/check_env.py` 自动探测系统环境并给出最优方案：
- **扫描版课本 OCR**：macOS 自动启用原生 **Apple Vision 高精度 OCR**（`vision_ocr.swift`，零额外模型）；Windows / Linux 自动优先调用 **Tesseract OCR**，若未安装则自动回退到 **Agent 多模态识图**。
- **PDF 排版导出**：自动优先调用 **WeasyPrint**；若未安装 `weasyprint`，自动回退本机 **Chrome / Edge / Chromium 无头打印（`--print-to-pdf`）** 导出 PDF。
- **PPTX / 录音**：`.pptx` 即使未装 LibreOffice 也支持纯 Python XML 兜底提取（仅老式 `.ppt` 需要 LibreOffice）；仅在存在超长录音需要切分时用到 `ffmpeg`。

推荐基础依赖（按需安装，`pymupdf` 为核心解析库）：

```bash
# 核心：PDF 解析（全平台通用）
pip3 install pymupdf

# macOS 可选增强：音频切片 + 精排 PDF + 旧版 .ppt 转换
brew install ffmpeg weasyprint
brew install --cask libreoffice
```

---

## 🛡️ 四、全模型自适应：弱模型保下限，强模型提上限（0 隐私回传）

很多同学会用不同的 AI 跑这份 Skill（甚至直接在 **豆包 / DeepSeek / 通义千问网页版** 里贴链接），仓库通过 **100% 本地闭环的脚本门禁 + 能力分级协议** 保证效果不打折扣（**绝不探测或回传任何模型名与个人数据**）：

| 场景 / 能力层级 | 核心机制 | 实际效果 |
| :--- | :--- | :--- |
| **🌐 纯网页无工具版**<br>（豆包 / DS / 千问网页） | 自动切入 `web-chat-fallback.md` 多轮微批陪跑协议 | 不卡死报错，引导分段上传课本/PPT，每轮完整写完 1 章并核对题号进度 |
| **🧱 全模型强制保底层**<br>（所有带终端的 Agent 必达） | ① `build_chapters.py` **单章微批落盘**；<br>② `gold-examples.md` **照猫画虎金标准样板**；<br>③ 预制 `quiz_template.html` **免手写前端**（只填 JSON）；<br>④ `audit_coverage.py --strict` **反偷懒硬拦截** | 彻底锁死下限：写了「此处略/同上/自行查阅」、漏 1 道真题或算错步骤直接打回重写 |
| **🚀 高智能模型上限解锁层**<br>（强推理 + 多模态 + 并行调度） | 自动释放 6 项深度加成：多 subagent 并发按章精讲、**命题基因热力矩阵**（轮动押题预警）、跨章串联与一题多解、定制矢量 SVG + PNG 视觉像素巡检、**阅卷人扣分陷阱剖析**、对抗式终稿自审 | 既吃透老师录音语气与原书细节，又产出教材级排版与考场实战策略 |

---

## 💬 五、日常复用口令（装好以后随时这样对 AI 说）

以后再复习别的科目（比如《计量经济学》《高等数学》《计算机网络》），不用再发链接，直接打开新课程文件夹对 AI 说一句就行：

> “用 **一键导出终极复习宝典** 帮我整理当前文件夹的《XXX》期末资料，资料全在里面。”

或补充你的具体偏好：

> “帮我一键导出终极复习宝典，包含原课本、PPT、历年真题和老师讲课录音，必须囊括文件夹里所有题目并高亮必考公式。”

---

## 📁 目录结构

```text
ultimate-exam-guide/
├── AGENTS.md                     # 跨 Agent 自动接管入口（收到链接即按协议初始化）
├── SKILL.md                      # Skill 主控流程与触发规范
├── assets/
│   └── quiz_template.html        # 模式 C 零依赖单文件离线交互刷题网站预制壳子
├── references/
│   ├── adaptive-tiers.md         # 零回传「保下限 · 提上限」能力分级执行协议
│   ├── gold-examples.md          # 跨学科 Few-Shot 金标准结构示范与 SVG 安全规范
│   ├── web-chat-fallback.md      # 豆包 / DeepSeek / 千问等纯网页无工具降级陪跑手册
│   ├── xuexitong-import.md       # 超星学习通浏览器自动登录与资料/PPT/题库导入指南
│   ├── mode-a-openbook.md        # 模式 A：开卷自查版制作蓝图
│   ├── mode-b-passguide.md       # 模式 B：一键通关版制作蓝图
│   └── mode-c-quizapp.md         # 模式 C：沉浸刷题版（交互网页+模拟卷）蓝图
└── scripts/
    ├── check_env.py              # 跨平台环境自检脚本（macOS / Windows / Linux）
    ├── extract_materials.py      # 资料自动分类盘点与无损预处理脚本（含 .pptx 纯 Python 兜底）
    ├── build_chapters.py         # 单章微批进度追踪（progress.json）与无损合并脚本
    ├── build_quiz_app.py         # 题库 JSON 校验与沉浸刷题 HTML 一键组装编译器
    ├── vision_ocr.swift          # macOS Apple Vision 并行高精度 OCR 脚本
    ├── md_to_html_pdf.py         # Markdown → 离线 HTML + PDF 编译器（WeasyPrint / 浏览器自动兜底）
    └── audit_coverage.py         # 100% 题目覆盖率、反偷懒严检（--strict）与 Quiz/PDF 质检
```

## 📄 License

[MIT License](./LICENSE)
