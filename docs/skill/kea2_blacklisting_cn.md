# 控件/区域与 Activity 黑白名单快速配置（`kea2-blacklisting`）

[English](kea2_blacklisting_en.md)

`kea2-blacklisting`（[skills/kea2-blacklisting/](../../skills/kea2-blacklisting/)）用于帮助用户在已经打开的 Android 页面上，通过自然语言快速配置 Kea2 黑白名单。用户只需说明想屏蔽哪些按钮、区域或页面，Agent 就会**只读采集**当前设备页面状态，自动匹配对应控件或 Activity，生成符合 Kea2 规范的规则、完成离线静态校验并增量写入配置文件，最后返回清晰的配置说明。

> **无需 MCP 服务**：该 Skill 直接使用当前环境的 Python、ADB、`uiautomator2` 与 Kea2，不依赖额外的模型 API 或自定义设备服务。

---

## 一、使用场景与能力

当你在测试设备上已经手动打开了某个页面，不想在后续 Fastbot 遍历时误触某些敏感按钮、广告区域或页面，只需直接对 Agent 说：

- **屏蔽单个控件**：“把当前页面里的‘退出登录’按钮黑掉。”
- **屏蔽界面区域（子树）**：“底部这一排推广广告卡片都不要点，帮我配到黑名单。”
- **条件屏蔽**：“仅在当前这个设置页面里，把右上角那个删除图标加到黑名单。”
- **Activity 黑/白名单**：“把当前打开的这个支付页面加到 Activity 黑名单里。”

Agent 会自动完成：
1. **只读采集**：读取当前前台包名、完整 Activity 类名与 UI 层级 XML（必要时辅以截图消歧），绝不点击、滑动、重启或清除 App 数据，保持当前页面原样。
2. **规则匹配与设计**：判断使用控件级（`global_block_widgets` / `block_*`）、树级（`global_block_tree` / `block_tree_*`）还是 Activity 级（`configs/abl.strings` / `configs/awl.strings`），优先选择稳定且受 Kea2 支持的选择器，避开 `instance=`、正则、位置查询、逻辑 XPath 等不支持语法。
3. **增量写入与离线校验**：保留已有配置不被覆盖，并使用 Kea2 官方 `U2StaticDevice` 引擎在本次采集的 XML 上执行离线校验，核对 XPath 转换、前置条件与实际命中节点。
4. **结构化反馈**：返回修改的文件路径、新增规则明细、离线命中结果与后续 `kea2 run` 生效方式说明。

---

## 二、安装 Skill

以 Claude Code 为例，直接向 Agent 发送以下请求即可安装到当前测试项目（注意保留 `references/` 和 `scripts/`）：

```text
请从 https://github.com/ecnusse/Kea2 下载 skills/kea2-blacklisting 完整目录（包含 references 和 scripts），安装到当前测试项目的 .claude/skills/kea2-blacklisting/ 目录下。
```

使用其他客户端时，将 `.claude/skills/` 替换为对应项目级目录（如 Codex 为 `.codex/skills/`，Cursor 为 `.cursor/skills/`，VS Code GitHub Copilot 为 `.github/skills/`）。

---

## 三、支持的配置类型与生效方式

| 配置类型 | 写入文件 | 规则形式 | `kea2 run` 生效方式 |
| --- | --- | --- | --- |
| 全局控件黑名单 | `configs/widget.block.py` | `global_block_widgets(d)` | 自动加载生效 |
| 条件控件黑名单 | `configs/widget.block.py` | `@precondition(...)` + `block_*(d)` | 自动加载生效 |
| 全局区域（子树）黑名单 | `configs/widget.block.py` | `global_block_tree(d)` | 自动加载生效 |
| 条件区域（子树）黑名单 | `configs/widget.block.py` | `@precondition(...)` + `block_tree_*(d)` | 自动加载生效 |
| Activity 黑名单 | `configs/abl.strings` | 每行一个完整 Activity 类名 | 需传 `--act-blacklist-file` |
| Activity 白名单 | `configs/awl.strings` | 每行一个完整 Activity 类名 | 需传 `--act-whitelist-file` |

> 注意：Activity 黑名单（`--act-blacklist-file`）与白名单（`--act-whitelist-file`）互斥，不能同时启用。更多底层机制详见 [黑白名单配置文档](../blacklisting_cn.md)。

---

## 四、配套工具脚本（`blacklist_tool.py`）

本 Skill 配套 [scripts/blacklist_tool.py](../../skills/kea2-blacklisting/scripts/blacklist_tool.py)，提供 4 个子命令：

- `inspect`：只读采集设备当前前台 `package`、`activity`、`hierarchy.xml`（可选 `--screenshot`）并输出精简控件树摘要。
- `summarize-xml`：离线解析已保存的 `hierarchy.xml`，支持按关键字检索节点与查看子树节点数量。
- `validate`：基于 AST 与 Kea2 `U2StaticDevice` 离线校验 `configs/widget.block.py`，检测不支持选择器、命名错误、前置条件结果、XPath 转换与当前页面实测命中节点。
- `update-activity-list`：安全增量增删 `configs/abl.strings` / `configs/awl.strings` 条目，自动去重、校验完整类名并支持清理默认占位行（`--drop-placeholders`）。

---

## 五、Skill 目录结构

```text
skills/kea2-blacklisting/
├── SKILL.md                             # 任务入口与完整工作规则
├── references/
│   └── blacklist-rules.md               # 选择器规范、配置模板与交付回复模板
└── scripts/
    └── blacklist_tool.py                # 只读采集、离线校验与 Activity 名单更新工具
```
