# Kea2 交互式测试与结果分析 Skill（`kea2-test` & `kea2-result-analysis`）

[English](kea2_test_and_analysis_en.md)

`kea2-test` 与 `kea2-result-analysis` 是一组配套使用的 Agent Skill，基于 **Kea2 MCP** 将“参数确认 → 启动与监控测试 → 结构化结果分析与报告生成”串成一条完整工作流，支持单机与多机并行测试。

- **`kea2-test`**（[skills/kea2-test/](../../skills/kea2-test/)）：通过交互式问答确认设备、包名、时长、性质脚本与 Activity 黑白名单等参数，经 MCP 启动并持续监控单台或多台设备上的 Kea2 测试任务。
- **`kea2-result-analysis`**（[skills/kea2-result-analysis/](../../skills/kea2-result-analysis/)）：仅基于 Kea2 MCP 返回的结构化结果与异常证据，生成带完整来源引用的单次实验或跨多台设备的合并分析报告。

---

## 一、使用前准备

1. 在 Python 3.10+ 虚拟环境中安装 Kea2 的 MCP 可选依赖：
   ```bash
   python -m pip install "kea2-python[mcp]"
   ```
2. 按 [MCP 配置说明](../../kea2/mcp/README_cn.md) 在你的 Agent 客户端中配置并连接 Kea2 MCP 服务。
3. 连接至少一台 Android 真机或模拟器（`adb devices` 可见）。

---

## 二、安装 Skill

安装 Python 包不会自动安装 Skill。以 Claude Code 为例，直接向 Agent 发送以下请求即可安装到当前测试项目：

```text
请从 https://github.com/ecnusse/Kea2 下载 skills/kea2-test 和 skills/kea2-result-analysis 两个完整目录（包含 references），安装到当前测试项目的 .claude/skills/ 目录下，分别保存为 .claude/skills/kea2-test/ 和 .claude/skills/kea2-result-analysis/。
```

使用其他客户端时，将目标路径替换为对应项目级目录（如 Codex 为 `.codex/skills/`，Cursor 为 `.cursor/skills/`，VS Code GitHub Copilot 为 `.github/skills/`）。安装完成后按客户端提示刷新技能或重启会话。

---

## 三、典型使用方式

### 1. 一体化启动测试并自动产出分析报告（`kea2-test` + `kea2-result-analysis`）
在对话中直接说：

> “我想用 Kea2 进行测试。”

Agent 会按以下流程自动推进：
1. 调用 MCP 检查已连接设备、项目初始化状态与已安装应用；
2. 分组询问并确认设备（单机或多机）、目标包名、测试时长、纯模糊测试或加载已有性质脚本、是否清理 App 数据等参数；
3. 校验配置并经你确认后启动测试任务、持续跟踪状态；
4. 全部任务结束后，自动把任务 ID 交给 `kea2-result-analysis` 拉取覆盖率、崩溃与性质违例证据，输出单机报告或跨设备合并分析报告。

### 2. 单独分析历史或已有任务（仅 `kea2-result-analysis`）
如果你已经有某次或多次实验的 `task_id`，可以直接要求分析：

> “帮我分析任务 `<task_id>` 的 Kea2 测试结果。”

或提供多个任务 ID 生成合并报告：

> “把 `<task_id_1>` 和 `<task_id_2>` 合并生成一份分析报告。”

---

## 四、延伸文档

- [MCP 扩展全流程使用手册（单机与多机测试）](../mcp_extension_cn.md)
- [Kea2 结果分析 Skill 详细手册与客户端目录表](../result_analysis_skill_cn.md)
- [历史目录任务注册说明](../task_registration_cn.md)
