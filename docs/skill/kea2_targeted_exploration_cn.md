# 针对目标功能压测入口的 Agent 引导探索与性质生成（`kea2-targeted-exploration`）

[English](kea2_targeted_exploration_en.md)

`kea2-targeted-exploration`（[skills/kea2-targeted-exploration/](../../skills/kea2-targeted-exploration/)）用于根据用户指定的 Android App 功能，由 Agent 直接在线探索控件导航路径并自动生成 Kea2 定向重入性质，让后续 Fastbot 遍历测试更多地停留在目标功能区域；同时通过**应用级语义导航图**沉淀历次已验证路径，在后续探索中复用共享前缀并单进程快进，显著加快探索速度、降低探索成本。

> **无需 MCP 服务**：该 Skill 直接使用当前环境的 Python、ADB 与 `uiautomator2`，不依赖额外的模型 API 或自定义设备服务。

---

## 一、使用场景与目标

当用户发现某个功能没有测到或测试不足时，只需对 Agent 说：

> “Omni Notes 的设置功能没怎么测到，帮我生成增强这部分测试的性质。”

Agent 自动连接设备，找到进入目标功能的路径，完成实机验证并生成独立可运行的 Kea2 性质文件。后续使用 Kea2 压测时：
- 在目标功能内部，由 Fastbot 自由探索（压测）；
- 离开目标功能后，性质按配置把应用带回目标功能；
- 反复执行，让测试预算集中用于用户关心的区域。

---

## 二、安装 Skill

以 Claude Code 为例，直接向 Agent 发送以下请求即可安装到当前测试项目（注意保留 `references/` 和 `scripts/`）：

```text
请从 https://github.com/ecnusse/Kea2 下载 skills/kea2-targeted-exploration 完整目录（包含 references 和 scripts），安装到当前测试项目的 .claude/skills/kea2-targeted-exploration/ 目录下。
```

使用其他客户端时，将 `.claude/skills/` 替换为对应项目级目录（如 Codex 为 `.codex/skills/`，Cursor 为 `.cursor/skills/`，VS Code GitHub Copilot 为 `.github/skills/`）。

---

## 三、用户使用流程

### 1. 用一句话指定目标（可选附带入口线索）
- 默认不需要用户手动演示路径或指出控件 ID。
- 如果用户知道大致入口或前置条件，也可以在开局顺带提示（例如“大概在左上角抽屉 → 设置里”或“保留现有数据，需先点进一条笔记”）：Agent 会将其作为**优先探索线索**并与导航图联动选锚点，所有操作仍以设备实机观察为准；若与实际页面不符则自动平滑回退常规探索。

### 2. Agent 在线探索（支持导航图查图快进）
1. 识别目标 App、包名、设备与运行环境，并询问一次探索前是否清除 App 数据（默认推荐保留，且绝不将清数据写入最终性质）。
2. **查图选锚点**：若该项目已有该 App 的语义导航图，先调用 `nav_graph_tool.py summarize` 读取极简拓扑摘要，结合目标功能与用户线索判断是否命中已有中转锚点（`anchor`）。
3. **单进程批量快进（命中时）**：调用 `nav_graph_tool.py replay` 在单次 `uiautomator2` 会话内连续跑完前缀路径并做轻量状态校验（不做每跳全量 XML dump），几秒内空降到锚点页面；若中途某跳失效，则自动降级该边并无缝切回在线探索。
4. **接力在线探索**：从锚点（或默认入口）通过控件选择器逐步操作（禁止坐标点击/滑动），到达目标功能并收集二值判据 `is_in_target()`。
5. **超预算求助机制**：默认探索预算为 50 次设备动作或 15 分钟（快进步数单独限额，不挤占常规预算）。若预算耗尽仍未到达目标，先将已走通路径回写进导航图，再向用户简短汇报并提供选项（提供一句高层线索追加一轮预算并用 `replay` 快进接力、就此 `blocked` 结束、或确认降级重入已验证的最深父页面；最多求助 2 轮）。
6. **增量回写导航图**：探索结束后调用 `nav_graph_tool.py merge` 将本次实机成功的页面节点与跳转边合并回共享导航图。

### 3. 自动生成并交付性质
默认输出到当前测试项目的 `generated_properties/<app>_<target>/`：

```text
generated_properties/
├── _nav_graphs/
│   └── <package>.json              # 应用级共享语义导航图（探索缓存，自动维护）
└── <app>_<target>/
    ├── property_<target>.py        # 独立自包含的 Kea2 性质文件
    └── exploration.json            # 本次探索记录（含离线判据检查与分段实测耗时）
```

- **单次目标默认只生成 1 个进入目标根入口的重入性质**，目标范围内的子页面交由 Fastbot 探索；生成代码经语法与内存离线判据检查，且完全独立自包含，运行 Kea2 时不依赖 `nav_graph.json`。

### 4. 加载性质运行 Kea2 压测
在已初始化的 Kea2 项目中加载生成的性质文件：

```bash
kea2 run -p <package> --running-minutes 20 propertytest discover -s generated_properties/<app>_<target> -p property_<target>.py
```

---

## 四、核心加速机制：语义导航图与路径复用

为了解决同一 App 多次探索时反复从零盲探、耗时高的问题，本 Skill 配套纯标准库工具 [nav_graph_tool.py](../../skills/kea2-targeted-exploration/scripts/nav_graph_tool.py) 维护应用级语义导航图 `generated_properties/_nav_graphs/<package>.json`：

- **节点（`nodes`）**：记录 `package`、`activity`、`overlay_type`（区分普通页、抽屉、弹窗）、结构签名 `signature`、一句话语义摘要 `semantic_summary` 及路过时可见的功能入口 `observed_entries`。
- **边（`edges`）**：记录已验证的控件 `selector`、前置约束、App 版本与健康度状态：
  - `verified`：当前版本实机验证通过，快进最优先选用；
  - `stale`：版本升级或首次失败后自动降级，仍允许快进尝试一次（跑通即转正）；
  - `broken`：连续失败 ≥ 2 次，自动从摘要与快进路径中跳过。
- **两级检索 + 单进程 `replay`**：先用 `summarize` 输出十几行极简摘要供 Agent 选锚点，再用 `replay` 在单个 Python 进程、单次 `u2` 连接内批量快进并做轻量实机校验，兼顾速度与可靠性。

---

## 五、Skill 目录结构

```text
skills/kea2-targeted-exploration/
├── SKILL.md                              # 任务入口与完整工作规则
├── references/
│   └── kea2_property_examples.md         # 性质模板、记录格式与离线判据检查规范
└── scripts/
    └── nav_graph_tool.py                 # 语义导航图摘要、最短路、单进程快进与增量合并工具
```
