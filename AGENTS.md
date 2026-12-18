# AI Agent Auto-Bootstrap Entrypoint (`ultimate-exam-guide`)

If a user gives you this GitHub repository URL (`https://github.com/kayzhou07/ultimate-exam-guide`) and asks you to organize their exam review materials (or simply drops this link), follow this exact protocol:

1. **Read [`SKILL.md`](./SKILL.md) in full first** — it contains the complete 5-phase workflow, templates, zero-omission rules, and verification scripts.
2. **Locate or Install `<SKILL_DIR>`**:
   - If you are reading this from a local clone, `<SKILL_DIR>` is the directory containing this file.
   - If you fetched this repository remotely over the web, clone it into your platform's global skill directory first:
     - Antigravity / Gemini CLI: `~/.gemini/config/skills/ultimate-exam-guide`
     - Claude Code: `~/.claude/skills/ultimate-exam-guide`
     - Workspace-local (Cursor / Codex / Cline / Windsurf): `.agents/skills/ultimate-exam-guide`
3. **Check Tool Capability & Adaptive Tier**:
   - **No Shell / No File-Write tools** (e.g., web chat Doubao / DeepSeek / Qwen): load [`references/web-chat-fallback.md`](./references/web-chat-fallback.md) and guide the user through the multi-turn micro-batch protocol cleanly.
   - **Local Tools Available**: load [`references/adaptive-tiers.md`](./references/adaptive-tiers.md) (enforce **Tier 1 Floor Guarantee**: single-chapter batching via `build_chapters.py`, zero-code Mode C assembly via `build_quiz_app.py`, and `--strict` anti-laziness gate via `audit_coverage.py`; if strong reasoning/subagent/multimodal capabilities exist, unlock **Tier 2 Ceiling upgrades**). Note: **never detect, log, or transmit the user's model name**.
4. **Run Phase 0 immediately (DO NOT skip asking the user!)**:
   - Run `python3 <SKILL_DIR>/scripts/check_env.py` to detect OS (`Darwin` / `Windows` / `Linux`), available OCR engine (`apple_vision` / `tesseract` / `agent_vision`), `ffmpeg`, and PDF renderer (`weasyprint` / `browser_headless`).
   - If the user provided a course folder, run `python3 <SKILL_DIR>/scripts/extract_materials.py --course-dir "<COURSE_DIR>" --dry-run`.
   - **Mandatory Upfront Questions** (ask before generating any final guide):
     1. 是否有**超星学习通**上的课程资料需要你先代为打开登录并导入（PPT 课件、资料库、题库、已截止作业）？若有，请先按 [`references/xuexitong-import.md`](./references/xuexitong-import.md) 执行。
     2. 选择制作模式：**开卷自查版** / **一键通关版** / **沉浸刷题版（推荐交互 HTML 刷题网站 + 多套原创仿真模拟卷）**。
     3. 选择导出格式：**精美 PDF** / **离线交互 HTML** / **PDF + HTML 双版本**。
4. **Never fabricate questions or page numbers**, never omit any question from the folder, and always verify 100% coverage with `<SKILL_DIR>/scripts/audit_coverage.py`.
