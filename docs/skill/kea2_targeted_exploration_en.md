# Agent-Guided Targeted Exploration & Property Generation (`kea2-targeted-exploration`)

[简体中文](kea2_targeted_exploration_cn.md)

`kea2-targeted-exploration` ([skills/kea2-targeted-exploration/](../../skills/kea2-targeted-exploration/)) enables a Coding Agent to directly explore an Android app online for a user-specified feature and automatically generate a standalone Kea2 re-entry property, keeping subsequent Fastbot stress testing focused on that target feature. It also maintains a **per-app semantic navigation graph** so future explorations can reuse verified path prefixes and fast-forward in a single process to significantly speed up exploration.

> **No MCP server required**: This skill uses Python, ADB, and `uiautomator2` directly in the current environment, with no extra model API or custom device service.

---

## 1. Use Case & Goal

When a feature has been under-tested during automated fuzzing, simply tell the agent:

> “Omni Notes' Settings feature hasn't been tested much — generate a property to strengthen testing for it.”

The agent connects to the device, discovers and verifies the navigation path to the target feature, and delivers a self-contained Kea2 property script. During subsequent `kea2 run` sessions:
- Inside the target feature, Fastbot explores freely (stress testing);
- Whenever Fastbot leaves the target feature, the property navigates the app back into it;
- Repeating this cycle concentrates fuzzing budget on the feature you care about.

---

## 2. Install the Skill

For Claude Code, send the following request to install the complete skill directory (including `references/` and `scripts/`) into the current test project:

```text
Download the complete skills/kea2-targeted-exploration directory, including references and scripts, from https://github.com/ecnusse/Kea2 and install it into the current test project's .claude/skills/kea2-targeted-exploration/ directory.
```

For other clients, replace `.claude/skills/` with the client's project-level skill directory (e.g., `.codex/skills/` for Codex, `.cursor/skills/` for Cursor, `.github/skills/` for VS Code GitHub Copilot).

---

## 3. Workflow

### 1. Specify the Target in One Sentence (Optional Hints Supported)
- By default, you do not need to demonstrate paths or specify widget IDs.
- If you already know a rough entry point or prerequisite, you may include it upfront (e.g., “probably under the left drawer → Settings” or “keep existing data and open a note first”). The agent uses it as a **high-priority exploration prior** alongside the navigation graph, verifies everything on the live device, and falls back smoothly to autonomous exploration if the UI differs.

### 2. Online Exploration with Navigation-Graph Fast-Forward
1. Identify the target app, package, device, and Python/`uiautomator2` environment, and ask once before exploration whether to clear app data (preserve data recommended; `app_clear` is never written into the generated property).
2. **Graph lookup**: If `generated_properties/_nav_graphs/<package>.json` exists, run `nav_graph_tool.py summarize` to read a compact topology summary and select the closest known anchor node (`anchor`).
3. **Single-process fast-forward (when matched)**: Run `nav_graph_tool.py replay` to execute the verified prefix in one `uiautomator2` session with lightweight per-hop checks (`app_current()` + key widget `.exists`, no per-hop full XML dump). If any hop fails due to UI changes, the edge is downgraded and the agent seamlessly takes over online exploration.
4. **Live exploration**: Starting from the anchor (or default entry), interact strictly via widget selectors (no coordinate taps/swipes), reach the target feature, and establish a binary `is_in_target()` predicate.
5. **Over-budget assistance**: Default budget is 50 device actions or 15 minutes (fast-forward hops have a separate cap). If budget is exhausted before reaching the target, verified steps are merged into the graph first, and the agent briefly reports progress with clear options: provide a high-level hint for one extra round (resuming via `replay`), stop as `blocked`, or downgrade to a verified parent page (up to 2 assistance rounds).
6. **Incremental graph merge**: After exploration, run `nav_graph_tool.py merge` to persist verified nodes and edges back into the shared navigation graph.

### 3. Property Generation & Deliverables
Outputs are written under `generated_properties/<app>_<target>/`:

```text
generated_properties/
├── _nav_graphs/
│   └── <package>.json              # Shared per-app semantic navigation graph (cache)
└── <app>_<target>/
    ├── property_<target>.py        # Standalone, self-contained Kea2 property file
    └── exploration.json            # Exploration trace, offline predicate checks & measured timings
```

- **By default, only one re-entry property targeting the feature's root entry is generated** (child pages are left for Fastbot to explore). The generated file passes syntax and in-memory offline predicate checks and has zero runtime dependency on `nav_graph.json`.

### 4. Run Stress Testing with Kea2
Load the generated property in an initialized Kea2 project:

```bash
kea2 run -p <package> --running-minutes 20 propertytest discover -s generated_properties/<app>_<target> -p property_<target>.py
```

---

## 4. Acceleration Mechanism: Semantic Navigation Graph

To avoid blind exploration from scratch across repeated tasks on the same app, [nav_graph_tool.py](../../skills/kea2-targeted-exploration/scripts/nav_graph_tool.py) (pure Python stdlib) maintains `generated_properties/_nav_graphs/<package>.json`:

- **Nodes (`nodes`)**: Store `package`, normalized `activity`, `overlay_type` (normal page vs. drawer/dialog), structural `signature`, concise `semantic_summary`, and `observed_entries` (visible entries seen in passing, even if not clicked yet).
- **Edges (`edges`)**: Store verified widget `selector`, preconditions, app version, and health status:
  - `verified`: Verified on the current app version; preferred for fast-forward.
  - `stale`: Auto-downgraded on app version change or first failure; still tried once and promoted back to `verified` on success.
  - `broken`: Failed twice consecutively; automatically skipped in summaries and path searches.
- **Two-stage lookup + single-process `replay`**: `summarize` keeps prompt context compact, while `replay` executes and lightly verifies the prefix in one process and one `u2` connection, delivering both speed and reliability.

---

## 5. Skill Directory Layout

```text
skills/kea2-targeted-exploration/
├── SKILL.md                              # Entry point & full workflow rules
├── references/
│   └── kea2_property_examples.md         # Property templates, JSON schema & offline check rules
└── scripts/
    └── nav_graph_tool.py                 # Graph summarize, path search, single-process replay & merge tool
```
