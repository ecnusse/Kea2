# Kea2 黑白名单配置规范与参考模板

本文档供 `kea2-blacklisting` Skill 在生成和校验黑白名单规则时参考，规则与 Kea2 运行时（`kea2/keaUtils.py`、`kea2/u2Driver.py`、`kea2/fastbotManager.py`）保持严格一致。

---

## 1. `configs/widget.block.py` 规则体系

Kea2 在 `kea2 run` 启动时自动加载 `<project_root>/configs/widget.block.py`，按函数名识别四类屏蔽规则：

| 范围 \ 规则类型 | 全局（始终生效） | 条件（`@precondition` 满足时生效） |
| --- | --- | --- |
| **控件级别**（仅屏蔽该控件本身） | `global_block_widgets(d)` | `@precondition(...)` + `block_*(d)`（不能以 `block_tree_` 开头） |
| **树级别**（屏蔽该控件及其整个子树） | `global_block_tree(d)` | `@precondition(...)` + `block_tree_*(d)` |

### 关键运行时行为

- **函数名决定类别**：未匹配上述四种命名模式的函数会被 Kea2 静默忽略。
- **条件函数必须加 `@precondition(lambda d: ...)`**：若 `block_*` / `block_tree_*` 未加 `@precondition`，Kea2 会打印警告并默认按全局生效处理。
- **前置条件参数是 `d`（`U2StaticDevice`），不是 `self`**：
  - 正确：`@precondition(lambda d: d(text="设置").exists)`
  - 错误：`@precondition(lambda self: self.d(text="设置").exists)`（那是测试性质 `TestCase` 的写法，在 `widget.block.py` 中会报错）
- **返回值**：返回包含 `d(...)` 或 `d.xpath(...)` 对象的列表（例如 `return [d(resourceId="...")]`）。
- **去重优先级**：若同一 XPath 同时出现在控件黑名单与树黑名单中，Kea2 会将其保留在树黑名单中。

### 推荐模板示例

```python
from kea2.utils import Device
from kea2.keaUtils import precondition


def global_block_widgets(d: "Device"):
    """全局屏蔽单个控件。"""
    return [
        d(resourceId="com.example.app:id/btn_logout"),
    ]


@precondition(lambda d: d(text="隐私设置").exists)
def block_privacy_delete_account(d: "Device"):
    """仅在隐私设置页屏蔽注销账号按钮。"""
    return [
        d(text="注销账号"),
    ]


def global_block_tree(d: "Device"):
    """全局屏蔽控件及其整个子树。"""
    return [
        d(resourceId="com.example.app:id/ad_banner_container"),
    ]


@precondition(
    lambda d: d.app_current().get("activity") == "com.example.app.HomeActivity"
    and d(resourceId="com.example.app:id/home_feed").exists
)
def block_tree_home_promo_section(d: "Device"):
    """仅在首页屏蔽推广卡片区域。"""
    return [
        d(resourceId="com.example.app:id/promo_card_root"),
    ]
```

### `@precondition` 编写建议

- 仅依赖**单次静态检查**可读的信息：`d(...).exists`、`d.xpath(...).exists`、`d.app_current()`。
- 不要在 `@precondition` 中执行任何设备动作（如 `click`、`sleep`）或外部 I/O。
- 若多个页面共用同一个 Activity（如单 Activity + 多 Fragment 架构），务必配合页面独有的标题或标志性控件 `.exists` 作为前置条件，不要只判断 Activity。

---

## 2. 支持与不支持的选择器清单

### 支持的选择器

1. **基础属性选择器 `d(...)`**：
   - 文本：`text`、`textContains`、`textStartsWith`
   - 描述：`description`、`descriptionContains`、`descriptionStartsWith`
   - 资源 ID 与类：`resourceId`、`className`、`packageName`、`index`
   - 布尔状态：`checkable`、`checked`、`clickable`、`scrollable`、`enabled`、`focusable`、`focused`、`selected`
     （注意：`longClickable` 在部分版本中与 Android XML 的 `long-clickable` 属性存在命名差异，优先用其他稳定属性定位）
2. **层级关系选择器**：
   - 子/孙元素：`d(resourceId="...").child(text="...")`
   - 兄弟元素：`d(text="Settings").sibling(className="android.widget.ImageView")`
3. **基础 XPath 选择器**：
   - 标准单条 XPath：`d.xpath('//*[@text="Private FM"]')`
   - `@` 简写：`d.xpath('@com.example.app:id/btn_share')`
   - XPath 子路径：`d.xpath('@android:id/list').child('/android.widget.TextView')`

### 不支持的选择器（严禁生成）

| 不支持类型 | 示例（禁止） | 替代方案 |
| --- | --- | --- |
| `instance` 参数 | `d(className="android.widget.Button", instance=2)` | 结合 `resourceId`、`text`、`description`、父容器 `.child()` 或兄弟 `.sibling()` 唯一定位 |
| 正则匹配 | `textMatches`、`classNameMatches`、`descriptionMatches`、`packageNameMatches`、`resourceIdMatches` | 改用 `textContains`、`textStartsWith`、`descriptionContains` 等 |
| 位置关系查询 | `.left()`、`.right()`、`.up()`、`.down()` | 改用共同父容器 `.child()` 或 `.sibling()` |
| 子元素查询方法 | `child_by_text`、`child_by_description`、`child_by_instance` | 改用 `.child(text=...)` 或 `.child(description=...)` |
| 链式 / 逻辑 XPath | `d.xpath(A).xpath(B)`、`d.xpath(A).parent()`、`d.xpath(A) & d.xpath(B)`、`d.xpath(A) \| d.xpath(B)` | 改用单条 XPath 谓词（如 `d.xpath('//*[@resource-id="..." and @text="..."]')`）或返回多个独立选择器 |

---

## 3. Activity 黑白名单（`configs/abl.strings` / `configs/awl.strings`）

- **文件格式**：纯文本，每行一个完整的 Activity 类名（如 `it.feio.android.omninotes.SettingsActivity`），不要写注释或空行。
- **默认占位行**：`kea2 init` 生成的初始文件包含 Fastbot 示例行（如 `com.ss.android.xxx.*`、`com.bytedance.xxxx.*`），写入真实 Activity 时应清理占位行。
- **互斥约束**：Activity 黑名单与白名单**不能同时启用**。启用白名单时，所有不在 `awl.strings` 中的 Activity 均会被拦截。
- **CLI 启用方式**（与 `widget.block.py` 不同，Activity 名单需要显式传参）：

```bash
# 启用 Activity 黑名单（自动推送本地 configs/abl.strings 到设备）
kea2 run -p <package> --act-blacklist-file ...

# 启用 Activity 白名单（自动推送本地 configs/awl.strings 到设备）
kea2 run -p <package> --act-whitelist-file ...
```

---

## 4. 交付回复模板

完成配置并离线校验通过后，按以下结构向用户返回简洁清晰的结果说明：

```markdown
### 已完成黑名单配置

- **目标页面**：`<package>` / `<full_activity>`
- **修改文件**：`<相对或可点击文件路径>`

#### 新增/更新规则
1. **<规则简述>**（`<控件黑名单 / 区域子树黑名单 / Activity 黑名单 / Activity 白名单>` · `<全局生效 / 条件生效>`）
   - **匹配元素**：`<text / content-desc / resource-id / bounds 或 Activity 类名>`
   - **配置位置**：`<函数名或文件名>`
   - **写入规则**：`<选择器代码 + 前置条件，或 Activity 条目>`

#### 离线校验结果
- 语法与选择器兼容性：通过（均使用 Kea2 支持的选择器，无 `//error`）
- 当前页面实测命中：`<每条规则转换后的 XPath、命中节点数及范围，确认无误伤>`

#### 生效说明
- `configs/widget.block.py` 在后续运行 `kea2 run` 时**自动加载生效**。
- （如修改了 `abl.strings` / `awl.strings`）Activity 黑/白名单需在 `kea2 run` 时附加 `--act-blacklist-file`（或 `--act-whitelist-file`）参数生效，且黑/白名单不可同时使用。
```
