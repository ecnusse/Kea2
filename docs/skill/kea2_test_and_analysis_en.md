# Kea2 Interactive Testing & Result Analysis Skills (`kea2-test` & `kea2-result-analysis`)

[简体中文](kea2_test_and_analysis_cn.md)

`kea2-test` and `kea2-result-analysis` are paired Agent Skills powered by **Kea2 MCP** that connect parameter collection, test launch/monitoring, and structured result analysis into one end-to-end workflow for both single-device and multi-device runs.

- **`kea2-test`** ([skills/kea2-test/](../../skills/kea2-test/)): Interactively collects and validates run parameters (devices, packages, duration, property scripts, Activity allow/block lists, clear-data choice), launches Kea2 tasks via MCP, and monitors execution until completion.
- **`kea2-result-analysis`** ([skills/kea2-result-analysis/](../../skills/kea2-result-analysis/)): Inspects structured experiment metrics and failure evidence exclusively through Kea2 MCP result tools and produces a sourced single-run or multi-device merged report.

---

## 1. Prerequisites

1. Install Kea2 with optional MCP dependencies in a Python 3.10+ virtual environment:
   ```bash
   python -m pip install "kea2-python[mcp]"
   ```
2. Configure and connect the Kea2 MCP server in your client following the [MCP setup guide](../../kea2/mcp/README.md).
3. Connect at least one Android device or emulator (`adb devices`).

---

## 2. Install the Skills

Installing the Python package does not install the skills. For Claude Code, send this request to install both skills into the current test project:

```text
Download the complete skills/kea2-test and skills/kea2-result-analysis directories, including references, from https://github.com/ecnusse/Kea2 and install them into the current test project's .claude/skills/ directory as .claude/skills/kea2-test/ and .claude/skills/kea2-result-analysis/.
```

For other clients, replace `.claude/skills/` with the client's project-level skill directory (e.g., `.codex/skills/` for Codex, `.cursor/skills/` for Cursor, `.github/skills/` for VS Code GitHub Copilot). Refresh skills or start a new session after installation.

---

## 3. Typical Usage

### 1. End-to-End Testing and Reporting (`kea2-test` + `kea2-result-analysis`)
Start by saying:

> “I want to test with Kea2.”

The agent will:
1. Check connected devices, project setup, and installed packages via MCP;
2. Ask for and confirm devices (single or multiple), target package(s), duration, pure fuzzing vs. existing property scripts, clear-data choice, and Activity restrictions;
3. Validate the setup, launch the task(s) upon confirmation, and monitor progress;
4. Automatically hand off the task ID(s) to `kea2-result-analysis` when finished to produce a single-run or merged analysis report.

### 2. Standalone Analysis (`kea2-result-analysis`)
If you already have one or more explicit `task_id` values:

> “Analyze the Kea2 test results for task `<task_id>`.”

Or request a merged report across multiple runs:

> “Produce a merged analysis report for `<task_id_1>` and `<task_id_2>`.”

---

## 4. Further Reading

- [Full MCP Extension Workflow Guide (Single-Device & Multi-Device)](../mcp_extension_en.md)
- [Detailed Result Analysis Skill Guide & Client Directory Table](../result_analysis_skill_en.md)
- [Historical Directory Task Registration Guide](../task_registration_en.md)
