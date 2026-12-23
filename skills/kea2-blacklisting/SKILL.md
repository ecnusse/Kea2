---
name: kea2-blacklisting
description: 根据用户在已打开的 Android 页面中指出的控件、区域或 Activity，只读采集当前页面层级并自动匹配、生成、离线校验并增量写入 Kea2 黑白名单配置（configs/widget.block.py、configs/abl.strings、configs/awl.strings）。适用于“把这个按钮黑掉”、“把底部广告栏配到黑名单”、“把当前页面加入 Activity 黑名单”等请求。
---

# Kea2 黑白名单快速配置

由当前 Agent 直接只读观察用户已在设备上打开的页面，定位目标控件、界面区域或 Activity，生成符合 Kea2 规范的黑/白名单规则，完成离线静态校验并增量写入项目配置，最后返回清晰的配置说明。无需 MCP 服务、额外模型 API 或自定义设备服务。

## 核心原则

- **设备严格只读**：用户已经手动打开目标页面，只读取前台应用、UI 层级 XML 与（按需）截图。禁止点击、滑动、按返回、重启 App 或清除 App 数据，不得破坏用户当前页面状态。
- **增量写入，不破坏已有配置**：保留 `configs/widget.block.py`、`configs/abl.strings`、`configs/awl.strings` 中用户已有的规则和注释，不整文件覆盖。
- **只用实测证据**：选择器与 Activity 名称必须来自本次设备采集到的真实 UI 层级和前台状态，禁止凭记忆或猜测编造 `resourceId`、文案或 Activity 类名。
- **校验通过再交付**：每次修改 `configs/widget.block.py` 后，必须用配套脚本在本次采集的 XML 上执行离线校验，确认语法、选择器支持性、前置条件和实际命中节点均符合预期。
- **低打扰交互**：目标明确且校验通过时，直接增量写入配置并返回详细说明；仅在存在真实歧义（如多设备未指定、匹配到多个无法区分的控件、项目未初始化、Activity 黑白名单互斥冲突）时暂停向用户确认。
- **保持工作区整洁**：临时采集的 `hierarchy.xml` / `screenshot.png` 写入系统临时目录，绝不写入 Skill 目录，也不遗留在项目根目录中。

## 1. 确认项目与环境

1. 定位当前 Kea2 测试项目根目录（包含 `configs/` 目录，特别是 `configs/widget.block.py`、`configs/abl.strings`、`configs/awl.strings`）。
   - 若项目尚未初始化（缺少 `configs/` 或目标配置文件），不要强行新建假项目结构；告知用户当前目录未初始化 Kea2 配置，询问是否执行 `kea2 init` 或由用户指定已有 Kea2 项目路径。
2. 确定可用于运行 [scripts/blacklist_tool.py](scripts/blacklist_tool.py) 的 Python 解释器（优先当前项目 `.venv` 或用户指定环境），确保该环境可导入 `uiautomator2`（用于设备只读采集）和 `kea2`（用于官方 `U2StaticDevice` 离线校验）。
   - 若环境或权限受限导致命令失败，按平台权限机制重试或明确报告具体错误，不编造设备观察结果。

## 2. 只读采集当前页面

使用选定 Python 解释器调用 [scripts/blacklist_tool.py](scripts/blacklist_tool.py) 的 `inspect` 子命令采集当前页面：

```bash
"<python>" "<skill_dir>/scripts/blacklist_tool.py" inspect --out-dir "<temp_dir>"
```

- 若用户已指定设备序列号，附加 `--serial <serial>`；若未指定且本机连接了多台设备，`inspect` 会返回设备列表并报错退出，此时向用户确认要操作哪台设备。
- 若用户使用视觉/位置描述（如“右上角图标”、“底部那排广告”、“红色按钮”、“弹窗里的取消”），或纯层级文本难以消歧时，附加 `--screenshot` 采集当前屏幕截图辅助定位。
- 读取 `inspect` 输出的 `package`、`activity`（规范化后的完整类名）与 `summary` 节点树；若需检索特定文本/ID，可对保存的 `hierarchy.xml` 运行 `summarize-xml --xml <path> --search <keyword>` 或 `--include-all`。
- 若用户描述的目标在当前页面中不存在，或命中多个在语义与位置上均无法区分的候选控件，列出候选控件的关键特征（文案、描述、ID、位置区域）向用户确认，不要猜测写入。

## 3. 判定配置类型与设计规则

编写规则前完整阅读 [references/blacklist-rules.md](references/blacklist-rules.md)，严格遵守支持/不支持的选择器清单和命名约定。

### 3.1 选择配置文件与作用粒度

| 用户意图 | 目标文件 | 配置方式 |
| --- | --- | --- |
| 屏蔽单个控件（按钮、图标、入口项等） | `configs/widget.block.py` | `global_block_widgets`（全局）或 `@precondition` + `block_*`（条件） |
| 屏蔽一片区域/容器及其内部所有子控件（广告栏、底栏、推荐列表等） | `configs/widget.block.py` | `global_block_tree`（全局）或 `@precondition` + `block_tree_*`（条件） |
| 屏蔽整个页面（Activity） | `configs/abl.strings` | 追加完整 Activity 类名 |
| 仅允许遍历指定页面（Activity 白名单） | `configs/awl.strings` | 追加完整 Activity 类名 |

### 3.2 判断全局 vs 条件（`widget.block.py`）

- **优先用条件屏蔽（`@precondition` + `block_*` / `block_tree_*`）**：
  - 用户明确说“在这个页面里黑掉 XX”；或
  - 目标控件选择器较为通用（如常见文案“删除”、“确定”、“设置”、无唯一 `resourceId` 的 `ImageButton`、列表项等），全局屏蔽容易误伤其他页面。
  - `@precondition(lambda d: ...)` 应使用当前页面稳定特征：可组合 `d.app_current().get("activity") == "<full_activity>"`（或后缀匹配）与页面独有控件 `.exists`（如页面标题或标志性 `resourceId`）。
- **适合用全局屏蔽（`global_block_widgets` / `global_block_tree`）**：
  - 用户明确要求全局屏蔽；或
  - 控件具有全局唯一的 `resourceId` 或明确不想在任何页面触发的全局按钮（如“退出登录”、“注销账号”、“立即支付”）。

### 3.3 选择器设计规范

- **优先级**：稳定的唯一 `resourceId` > `description` > 稳定 `text` > 组合属性（如 `className` + `text`/`description`/`resourceId`） > `.child(...)` / `.sibling(...)` > 基础 `d.xpath(...)`。
- **严禁使用 Kea2 不支持的选择器**：
  - `instance=` 参数
  - 正则匹配（`textMatches`、`classNameMatches`、`descriptionMatches`、`packageNameMatches`、`resourceIdMatches`）
  - 位置关系查询（`.left()`、`.right()`、`.up()`、`.down()`）
  - 子元素查询方法（`child_by_text`、`child_by_description`、`child_by_instance`）
  - 链式 XPath（`.xpath().xpath()`）、`.parent()`、以及带 `&` / `|` 逻辑运算符的 XPath
- 树级别屏蔽（`global_block_tree` / `block_tree_*`）必须选中覆盖目标区域的**最小公共容器节点**，避免误选过大的父容器把整页都屏蔽掉。

### 3.4 Activity 黑白名单注意事项

- `abl.strings`（黑名单）与 `awl.strings`（白名单）在 `kea2 run` 中**互斥**，不能同时启用。若另一份名单中已有用户自定义的真实 Activity（非默认示例 `com.ss.android.xxx.*` / `com.bytedance.xxxx.*`），在操作前提示用户注意互斥关系。
- 写入时使用完整 Activity 类名（如 `it.feio.android.omninotes.SettingsActivity`），每行一个，不写注释或空行。
- 若目标文件只包含 `kea2 init` 生成的示例占位行（`com.ss.android.xxx.*`、`com.bytedance.xxxx.*`），通过 `update-activity-list --drop-placeholders` 清理占位行后再写入真实 Activity，并在最终说明中告知用户。

## 4. 增量写入与离线校验

### 4.1 修改 `configs/widget.block.py`

- 保持文件顶部 `from kea2.utils import Device` 与 `from kea2.keaUtils import precondition` 完整。
- 函数名必须严格符合 Kea2 加载约定：
  - 全局控件：`global_block_widgets(d: "Device")`
  - 全局子树：`global_block_tree(d: "Device")`
  - 条件控件：以 `block_` 开头且不以 `block_tree_` 开头（如 `block_settings_logout(d: "Device")`），并加 `@precondition(...)`
  - 条件子树：以 `block_tree_` 开头（如 `block_tree_home_ad_banner(d: "Device")`），并加 `@precondition(...)`
- 已有函数保留原内容，只做去重增量追加；新条件函数追加到文件末尾，使用语义清晰的英文蛇形命名。

修改完成后，立即执行离线校验：

```bash
"<python>" "<skill_dir>/scripts/blacklist_tool.py" validate \
  --file "<project_root>/configs/widget.block.py" \
  --xml "<temp_dir>/hierarchy.xml" \
  --package "<package>" \
  --activity "<activity>"
```

校验通过标准：
1. `ok` 为 `true`，`errors` 为空（无语法错误、无不支持的选择器、无 `//error` XPath、无无法导入问题）。
2. 本次新增或修改的规则在当前页面上：`precondition_passed` 为 `true`（若是条件规则），且 `matched_count >= 1`。
3. 核对 `matched_nodes` 中的 `text` / `content_desc` / `resource_id` / `bounds`（以及树屏蔽的 `subtree_node_count`），确认精准命中用户指定的目标，没有误命中同页其他无关控件。
4. 若校验不通过或命中范围不准确，修正选择器并重新运行 `validate`，直至完全通过。

### 4.2 修改 `configs/abl.strings` 或 `configs/awl.strings`

使用配套脚本安全增量更新：

```bash
"<python>" "<skill_dir>/scripts/blacklist_tool.py" update-activity-list \
  --file "<project_root>/configs/abl.strings" \
  --add "<full_activity>" \
  --drop-placeholders
```

检查返回的 JSON，确认目标 Activity 已写入且无重复行。

## 5. 返回配置说明

校验全部通过后，严格参考 [references/blacklist-rules.md](references/blacklist-rules.md) 中的“交付回复模板”向用户返回简洁清晰的结果说明，必须包含：

1. **配置概览与修改的文件**（列出实际修改的配置文件路径）。
2. **新增/更新的规则明细**：每条规则的类型（控件 / 区域子树 / Activity 黑名单或白名单）、生效范围（全局 / 条件及前置条件）、在当前页面匹配到的元素特征（文案/描述/ID/坐标范围或 Activity 类名）以及写入的具体代码或条目。
3. **离线校验结果**：说明已基于当前页面实时层级完成静态校验，给出转换后的 XPath 与实际命中节点数（树屏蔽同时说明覆盖的子节点数量），确认无误伤。
4. **后续生效说明**：
   - `configs/widget.block.py` 会在后续执行 `kea2 run` 时**自动加载生效**，无需额外参数。
   - `configs/abl.strings` / `configs/awl.strings` 需要在执行 `kea2 run` 时显式附加 `--act-blacklist-file` 或 `--act-whitelist-file` 参数才会生效（且二者不能同时启用），并给出可直接参考的命令示例。
5. 不主动启动压测；若用户要求撤回、调整或补充更多黑名单项，继续在当前配置基础上增量调整。
