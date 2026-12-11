# Kea2 性质与探索记录参考

以下使用虚构应用展示结构，不能把示例定位器当作设备证据。实际交付必须使用本次探索得到的值，去除未观察到的分支。代码保持 Python 3.8 兼容。

## 性质结构

Kea2 注入 `self.d`；不要在 setUp 中重新连接默认设备。前置条件只读取状态，不重启、不点击、不等待循环。部分 Kea2 版本使用静态驱动检查前置条件，优先使用 `app_current()` 和基础选择器 `.exists`。

重启单独封装为 `restart_app(self)`，仅负责停止、启动及必要的简短等待。具体重入控件操作直接写在性质方法中；不要再增加包办整条路径的 `enter_target()`。单次目标默认只生成 1 个进入目标根入口的重入性质，子页面留给 Fastbot 探索，不为每个子页面单独写重入性质；仅在用户明确指定多个独立目标入口时才写多个性质并共用重启函数。

探索前清数据是经用户选择的一次性初始化，不属于重入性质。即使本次探索选择清除，`restart_app()` 仍只停止并启动，不能加入 `app_clear()` 或 `pm clear`。已观察的首次引导如需保留，须以相应控件存在为条件写在性质中，避免每次重入假定首次引导仍存在；人工登录作为运行前提说明。

```python
from time import sleep
import unittest

from kea2 import precondition, prob

PACKAGE = "org.example.notes.debug"
# Observed full class name; applicationId and class namespace differ.
SETTINGS = "org.example.notes.SettingsActivity"


def is_in_target(self):
    current = self.d.app_current() or {}
    package = current.get("package")
    activity = current.get("activity")
    if not package or not activity:
        return False
    # Normalize Android's relative Activity notation.
    if activity.startswith("."):
        activity = package + activity
    # Valid ONLY if exploration establishes that this entire Activity
    # represents the target, including the observed child pages.
    return package == PACKAGE and activity == SETTINGS


def not_in_target(self):
    return not is_in_target(self)


def restart_app(self):
    """Restart through the default entry, preserving application data."""
    self.d.app_stop(PACKAGE)
    sleep(1)
    self.d.app_start(PACKAGE)
    sleep(1)


class TargetFeatureTest(unittest.TestCase):
    @prob(1.0)
    @precondition(not_in_target)
    def test_reenter_target(self):
        """Re-enter target; let Fastbot explore after navigation."""
        restart_app(self)
        # Illustrative selectors: replace with this exploration's evidence.
        self.d(description="Open navigation").click()
        sleep(1)
        self.d(resourceId=PACKAGE + ":id/settings_entry").click()
        sleep(1)
```

示例中的一秒等待仅展示写法，按本次探索的实际需要保留或调整，不机械地为每个动作加等待。最终性质不添加逐步超时检查、重试、轮询、自定义超时异常或最终到达断言；保留驱动自身的等待与异常行为。Agent 在线探索时仍须观察并确认到达目标，不把生成请求扩展为独立设备回放。

## 状态判断变体

- 包名与 Activity 分别来自观察。示例故意使用不同命名空间：`org.example.notes.debug` 与 `org.example.notes.SettingsActivity`。代码中的目标 Activity 使用完整字面量，禁止从 PACKAGE 拼接猜测；resourceId 也须核对实际观察值。
- 保存 Activity 原始值、读取来源（如 app_current 或 ADB resumed component）和规范化值。只有点开头的相对值才用其所属包名展开；已有完整名称直接保留。来源不一致时重新检查当前状态，不挑一个猜测值交付。

- 多 Activity 目标：用实际确认的 Activity 集合替代单个 SETTINGS，相应记录每个成员的证据。
- 同一 Activity 多功能：结合包名、Activity 和稳定控件，例如某目标工具栏的 ID 与目标标签；不满足完整 inside 判据即重入，无需列举其他页面。
- inside 判据应兼容已观察的目标子页面，避免只用入口页标题导致子页面误触发；控件暂时消失导致不满足判据时也会重入，应披露这一限制。
- 页面仍在目标 Activity 内的系统弹窗或相关子页面是否算目标，必须依据观察说明。
- 同包其他 Activity、非本包页面和成功读取的空状态都返回 False，触发重入。outside 是 inside 的逻辑补集，不需要单独的观测白名单。
- 设备查询异常保持为可见错误，不捕获后伪装为 inside/outside；不要引入 unknown 分类或因状态未观察而跳过重入。

## exploration.json 格式

使用 JSON（非 YAML），字段如下。记录实际值，不填写虚构证据；失败任务允许 `route` 为空、`property_file` 为 null。

| 字段 | 内容 |
| --- | --- |
| schema_version | 固定为 1 |
| request | 用户原始目标描述 |
| app | package、已确认的显示名称和可获取的版本 |
| device | serial；必要时补充系统版本 |
| environment | 实际使用的 python_executable、python_version、uiautomator2 导入结果；失败时记录失败阶段及错误，不将解释器启动失败写成依赖未安装 |
| target | 名称、页面或功能范围、已观察的子页面、未确认范围 |
| startup | stop_then_default_launch、实际观察的启动状态、reentry_preserves_data=true；initial_data_choice 为 preserve/clear，clear_performed 为实际执行成功与否，清除时记录用户明确选择、设备、包名及结果 |
| budget | 最大动作数、最大秒数和基于真实时间戳计算的实际使用量（区分 `fast_forward_seconds` 与 `target_exploration_seconds`，禁止拍脑袋估算；触发超预算求助时可选记录 `assistance_rounds`） |
| steps | 按顺序保存下面描述的操作记录 |
| route | 有效路径的 step id 列表，包含启动及必要状态处理；不包含一次性清数据和人工认证 |
| target_rules | inside 判据、对应 evidence_step_ids、outside 固定为 not_inside；不含 unknown 策略 |
| execution | probability、实际采用的简短等待时长（如有），不要求自定义超时配置 |
| status | reached 或 blocked |
| blockers | 阻塞原因数组，成功时可为空 |
| validation | reached_during_exploration、python_syntax_checked、evidence_consistency_checked、predicate_checks（输入来源、预期、实际及通过情况）、independent_replay=false、stress_test_run=false；可选 graph_reused_steps（复用快进步数）与 graph_updated（是否回写导航图） |
| property_file | 生成性质相对 exploration.json 的路径，或 null |

每个 step 包含唯一 id、时间、before、action、after、outcome，以及可选字段 `label`、`reusable`、`preconditions`、`reused_from_edge_id`（复用导航图边时填写原 edge id，否则为 null）。

- before/after：包名、Activity、与导航有关的关键控件属性（可选 `overlay_type`、`title`、`selected_tab`、`key_resource_ids`、`semantic_summary`、`observed_entries` 以供合并进语义导航图）；不需要全量页面正文。
- action：type 和相应参数，例如 click 的 selector、press 的 key、启动的 package。可记录实际使用的组合选择器结构。
- outcome：success/failed、观察到的变化或失败原因。失败动作同样保留。
- action 的选择器应能在操作前的观察中找到依据。边界信息不作为点击参数。
- 使用标准 JSON 类型；字段缺失用 null 或明确的未确认状态表达，不猜测。

## 语义导航图工具（`scripts/nav_graph_tool.py`）

项目级共享导航图位于 `generated_properties/_nav_graphs/<package>.json`，由纯标准库脚本 `scripts/nav_graph_tool.py` 读写，避免 Agent 手改大 JSON：

```text
# 1. 查看极简拓扑摘要（选锚点）
python skills/kea2-targeted-exploration/scripts/nav_graph_tool.py summarize --graph generated_properties/_nav_graphs/<package>.json

# 2. 单进程批量快进并做轻量校验（推荐，单次 u2 连接、不做每跳全量 XML dump，自动更新边状态并返回 steps 与实测 elapsed_seconds）
python skills/kea2-targeted-exploration/scripts/nav_graph_tool.py replay --graph generated_properties/_nav_graphs/<package>.json --to <anchor_node_id> --serial <device_serial>

# （可选）仅查看最短可用路径而不执行（清数据时可加 --avoid-constraints）
python skills/kea2-targeted-exploration/scripts/nav_graph_tool.py path --graph generated_properties/_nav_graphs/<package>.json --to <anchor_node_id>

# （可选）手动更新单条边状态（ok 转正为 verified，fail 首次降级 stale、连续两次标 broken）
python skills/kea2-targeted-exploration/scripts/nav_graph_tool.py mark-edge --graph generated_properties/_nav_graphs/<package>.json --edge <edge_id> --result ok --version <app_version>

# 4. 探索结束后增量合并本次实机成功步骤
python skills/kea2-targeted-exploration/scripts/nav_graph_tool.py merge --graph generated_properties/_nav_graphs/<package>.json --exploration <exploration.json>
```

最终生成的 `property_<target>.py` 仍保持完全独立自包含（将实机验证通过的复用步骤展开写入），不依赖 `nav_graph.json`。

## 加载方式

从已初始化的 Kea2 测试项目执行，按用户 App、输出路径和运行时长替换参数：

```text
kea2 run -p org.example.notes --running-minutes 20 propertytest discover -s generated_properties/example_settings -p property_settings.py
```

多设备时先检查当前版本 CLI 的设备选择选项，再明确指定同一设备。目录有空格时加引号。不要直接运行 `python property_settings.py` 或添加 `unittest.main()` 来启动压测。

## 静态检查与交付

使用 `ast.parse` 检查 Python、`json.loads` 检查 JSON，不导入执行性质。检查 route 和 target_rules 引用的 step id 存在，概率位于 (0, 1]，性质路径存在，代码中无坐标动作和未替换的示例值。

## 离线判据检查

生成完成后必须检查代码与证据的一致性，并对生成文件的实际判断函数做无设备验证：

1. 对照 steps 和 target_rules 核对包名、完整 Activity、控件组合和交付描述。检查实际常量值，不能仅比较变量名。禁止根据简短类名重新拼接 applicationId。
2. 使用 AST 从生成文件中提取判断函数、其必要的纯辅助函数及字面量常量到隔离命名空间。先检查这部分只进行状态读取与纯计算；不执行模块 imports、装饰器、类体、启动代码或导航函数，不任意 eval 模块表达式。
3. 提供内存假设备，仅支持返回记录的 `app_current()` 与判据所需的只读控件匹配。所有写操作及未实现调用立即报错。控件判据必须使用已记录的相关控件属性真实匹配，不能为了让测试通过把 `.exists` 恒定设为 True；证据不足时补充记录或报告阻塞。
4. 对每个已确认目标入口/子页面记录，期望 `is_in_target=True`、`not_in_target=False`；对已确认非目标记录，期望相反。预期来自探索语义和证据，不能从待测代码反推。另加非本包、空状态，以及适用时相对 Activity 形式的离线边界输入，明确标为 synthetic，不冒充设备观察。
5. 尤其覆盖 applicationId 与 Activity 命名空间不同的情况。若本次已观察到此情形，必须使用原始记录测试，不能把输入改成代码中的错误拼接值。设备查询抛出异常时应保持错误可见。
6. 将各输入的 evidence_step_id（或 synthetic 标识）、预期值、实际值和通过情况写入 validation.predicate_checks。修改后重测；未运行或失败不能填通过。离线检查不证明未观察页面的语义正确，也不证明导航可重放。

检查代码仅供生成阶段临时执行，不增加第三份交付文件，也不把测试断言写进最终性质。Kea2 运行报告中的“性质通过”仅说明方法执行未报错，不能替代前置条件正确性检查。

对话按下面模板交付，不默认附运行命令或完整代码；用户询问或要求运行时再使用上面的加载方式。不要生成 README、YAML 或额外的自动回放脚本，不把语法检查称为设备测试通过。

## 成功交付回复模板

用本次实际结果替换尖括号内容，文件使用真实绝对路径的可点击链接。此模板只用于探索成功且性质生成完成的情况；阻塞时报告实际进度与原因，不套用“已完成”或“已走通”。

```markdown
已完成<目标功能>的定向探索与性质生成，产物在 `<输出目录>/`：

- [property_<target>.py](<性质文件绝对路径>)
- [exploration.json](<探索记录绝对路径>)

**入口路径（已在设备上走通）**

<默认启动后的实际页面> → <控件操作及标识> → <目标页面/Activity>。<若复用了导航图快进前缀，简短注明“前 N 步复用导航图并经本次实机验证”>。

**目标范围与判定依据**

<实际观察到的根页面、子页、相关对话框及对应 Activity，说明纳入目标的依据>。
inside 判据为：<与生成代码一致的包名、Activity 集合或控件组合>。
<不满足判据的状态>会按配置触发重入。<有实质影响的范围限制，如有>。

**性质**

- `@prob(<实际概率>)`，`@precondition(<实际判断函数>)`，<实际次数限制情况>。
- `<实际重启函数>(self)` 负责停止和默认入口启动（保留数据）；导航为<性质中实际的控件操作序列及必要简短等待>。
- <本次清数据选择及实际结果>；清数据未写入性质。
- 生成性质未独立回放，尚未验证压测效果。
```

清数据选择保留时写“本次保留 App 数据”；明确选择且成功执行时写“清数据仅为本次一次性初始化（用户已选择清除）”。不得把授权当作执行成功。目标范围不能因为页面由设置直接进入就自动扩大；不能在仅使用 Activity 判据时推断所有系统弹窗、浮层均会触发重入。概率表示满足条件时的调度概率，不保证即时重入。
