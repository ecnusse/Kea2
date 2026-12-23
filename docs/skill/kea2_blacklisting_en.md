# Quick Widget/Region & Activity Blacklisting (`kea2-blacklisting`)

[中文](kea2_blacklisting_cn.md)

`kea2-blacklisting` ([skills/kea2-blacklisting/](../../skills/kea2-blacklisting/)) helps users quickly configure Kea2 blacklists/whitelists from an already-open Android screen using natural language. Once you describe which buttons, UI regions, or Activities to block, the agent performs a **read-only inspection** of the current screen, matches the targets, generates Kea2-compatible rules, validates them offline against the captured hierarchy XML, incrementally updates your project config files, and returns a concise summary.

> **No MCP server required**: This skill uses your environment's Python, ADB, `uiautomator2`, and Kea2 directly, with no extra model APIs or custom device services.

---

## 1. Use Cases & Capabilities

When you already have a target page open on your Android device and want Fastbot to avoid tapping sensitive buttons, ad banners, or specific Activities, simply tell the agent:

- **Block a single widget**: *"Block the 'Log out' button on this screen."*
- **Block a UI region (subtree)**: *"Add the bottom promo banner area to the blacklist so none of its children get tapped."*
- **Conditional block**: *"Only on this Settings page, block the delete icon in the top-right corner."*
- **Activity blacklist/whitelist**: *"Add the current payment page to the Activity blacklist."*

The agent automatically:
1. **Inspects read-only**: Reads the foreground package, full Activity class name, and UI hierarchy XML (plus an optional screenshot when visual disambiguation is needed) without clicking, swiping, restarting, or clearing app data.
2. **Designs compliant rules**: Chooses widget-level (`global_block_widgets` / `block_*`), tree-level (`global_block_tree` / `block_tree_*`), or Activity-level (`configs/abl.strings` / `configs/awl.strings`) rules using only Kea2-supported selectors (avoiding `instance=`, regex matchers, positional queries, and unsupported XPath operators).
3. **Updates incrementally & validates offline**: Preserves existing rules in `configs/` and validates `configs/widget.block.py` offline with Kea2's `U2StaticDevice` against the captured XML to verify XPath conversion, preconditions, and exact matched nodes.
4. **Delivers a clear summary**: Reports the modified files, added rules, offline match results, and how the configuration takes effect on `kea2 run`.

---

## 2. Installation

For Claude Code, send the following prompt to install the skill into your current test project (preserving `references/` and `scripts/`):

```text
Download the complete skills/kea2-blacklisting directory (including references and scripts) from https://github.com/ecnusse/Kea2 and install it into the current test project's .claude/skills/kea2-blacklisting/ directory.
```

For other clients, replace `.claude/skills/` with your client's project skill directory (e.g., `.codex/skills/` for Codex, `.cursor/skills/` for Cursor, `.github/skills/` for VS Code GitHub Copilot).

---

## 3. Supported Configurations & Activation

| Rule Type | Config File | Format | Activation in `kea2 run` |
| --- | --- | --- | --- |
| Global widget blacklist | `configs/widget.block.py` | `global_block_widgets(d)` | Loaded automatically |
| Conditional widget blacklist | `configs/widget.block.py` | `@precondition(...)` + `block_*(d)` | Loaded automatically |
| Global subtree blacklist | `configs/widget.block.py` | `global_block_tree(d)` | Loaded automatically |
| Conditional subtree blacklist | `configs/widget.block.py` | `@precondition(...)` + `block_tree_*(d)` | Loaded automatically |
| Activity blacklist | `configs/abl.strings` | One full Activity class name per line | Requires `--act-blacklist-file` |
| Activity whitelist | `configs/awl.strings` | One full Activity class name per line | Requires `--act-whitelist-file` |

> Note: `--act-blacklist-file` and `--act-whitelist-file` are mutually exclusive and cannot be enabled simultaneously. See [Blacklisting Documentation](../blacklisting.md) for full engine details.

---

## 4. Helper CLI (`blacklist_tool.py`)

This skill ships with [scripts/blacklist_tool.py](../../skills/kea2-blacklisting/scripts/blacklist_tool.py), offering four subcommands:

- `inspect`: Read-only capture of foreground `package`, `activity`, `hierarchy.xml` (optional `--screenshot`), and a compact UI node summary.
- `summarize-xml`: Offline summary and keyword search over a saved `hierarchy.xml`.
- `validate`: Offline AST + Kea2 `U2StaticDevice` validation of `configs/widget.block.py`, catching unsupported selectors, naming mistakes, precondition evaluation, XPath conversion, and exact matched nodes.
- `update-activity-list`: Safe incremental add/remove for `configs/abl.strings` / `configs/awl.strings` with deduplication, full class name checks, and `--drop-placeholders`.

---

## 5. Skill Layout

```text
skills/kea2-blacklisting/
├── SKILL.md                             # Entry point and workflow rules
├── references/
│   └── blacklist-rules.md               # Selector rules, templates, and summary format
└── scripts/
    └── blacklist_tool.py                # Read-only inspector, offline validator, and Activity list helper
```
