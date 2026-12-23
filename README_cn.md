<div align="center">

[![PyPI](https://img.shields.io/pypi/v/kea2-python.svg)](https://pypi.python.org/pypi/kea2-python)
[![PyPI Downloads](https://static.pepy.tech/badge/kea2-python)](https://pepy.tech/projects/kea2-python)
![Python](https://img.shields.io/badge/python-3.8%2B-blue)
[![Ask DeepWiki](https://img.shields.io/badge/Ask-DeepWiki-blue)](https://deepwiki.com/ecnusse/Kea2)

[<img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white" />](https://github.com/ecnusse/Kea2)
[<img src="https://img.shields.io/badge/Gitee-333333?style=for-the-badge&logo=gitee&logoColor=white" />](https://gitee.com/XixianLiang/Kea2) 

**[English](/README.md) | 简体中文**

</br>

<img src="docs/images/kea2_logo.png" alt="kea_logo" style="border-radius: 14px; width: 20%; height: 20%;"/>


<a href="https://en.wikipedia.org/wiki/Kea">Kea2的Logo：一只擅长发现“bugs”的大型鹦鹉</a>

</div>

</br>

### [:blue_book: User Manual](/docs/manual_en.md) | [:blue_book: 用户手册](/docs/manual_cn.md)

## 简介

Kea2是一个易用的移动应用模糊测试工具。其核心*创新点*是能够融合自动化UI测试与脚本（通常由人工编写），从而赋能自动化UI测试以人类智能，有效发现*崩溃错误*及*非崩溃功能（逻辑）错误*。

Kea2目前基于[Fastbot 3.0](https://github.com/ecnusse/Fastbot_Android)（原始[FastBot 2.0](https://github.com/bytedance/Fastbot_Android)的修改和增强版本，*字节跳动工业级自动化UI测试工具*）及[uiautomator2](https://github.com/openatx/uiautomator2)（*一款易用且稳定的Android自动化库*）构建。  
Kea2目前支持[Android](https://en.wikipedia.org/wiki/Android_(operating_system))应用。

https://github.com/user-attachments/assets/6120d8f5-5a9d-4ead-b27e-840c8757e28e




## 创新点及重要特性

<div align="center">
    <div style="max-width:80%; max-height:80%">
    <img src="docs/images/intro.png" style="border-radius: 14px; width: 80%; height: 80%;"/> 
    </div>
</div>

- **特性 1**（查找稳定性问题）：集成了[Fastbot](https://github.com/bytedance/Fastbot_Android)的全部能力，用于压力测试和查找*稳定性问题*（即*崩溃错误*）；

- **特性 2**（自定义测试场景\事件序列\黑白名单\黑白控件[^1]）：运行Fastbot时可自定义测试场景（例如测试特定的App功能、执行特定的事件序列、进入指定UI页面、达到特定App状态、将指定Activity/UI控件/UI区域加入黑名单），并且在*python*脚本语言和[uiautomator2](https://github.com/openatx/uiautomator2)驱动的支持下，这些自定义功能具有高度可用性和灵活性；

- **特性 3**（支持断言机制[^2]）：在运行Fastbot时支持自动断言，来源于[Kea](https://github.com/ecnusse/Kea)的[基于性质的测试](https://en.wikipedia.org/wiki/Software_testing#Property_testing)理念，用于发现*逻辑错误*（即*非崩溃功能性错误*）。

对于**特性 2 和 3**，Kea2允许你专注于需要测试的App功能，而无需担心如何到达这些功能，只需让Fastbot帮你完成这些工作。这样你的脚本通常会编写得简短、稳健且容易维护，对应的App功能也能够得到更充分的压力测试！

**Kea2三大特性的能力对比**

|                                                  | **特性 1** | **特性 2** | **特性 3** |
| ------------------------------------------------ | ---------- | ---------- | ---------- |
| **发现崩溃错误**                                  | :+1:       | :+1:       | :+1:       |
| **发现深层状态中的崩溃错误**                      |            | :+1:       | :+1:       |
| **发现非崩溃功能（逻辑）错误**                    |            |            | :+1:       |


## Kea2的用户

Kea2（及其理念）已被以下用户/项目使用或集成：

<div align="center">
<table>
  <tr>
    <td><img src="https://github.com/user-attachments/assets/f4eefbe3-1a4c-4a6e-acca-b97d35e34487" alt="Huawei" width="180"></td>
    <td><img src="https://github.com/user-attachments/assets/c8da7eb1-c7bd-4fc8-ac7c-ee241168566c" alt="WeChat Pay" width="180"></td>
    <td><img src="https://github.com/user-attachments/assets/741f7796-c3d7-47c1-b79a-933c0a241613" alt="ByteDance" width="180"></td>
  </tr>
  <tr>
    <td><img src="https://github.com/user-attachments/assets/cef587b2-0142-40ed-91f0-baf087d0a03a" alt="WeChat" width="180"></td>
    <td><img src="https://github.com/user-attachments/assets/8334d717-c9d2-4fda-ad9b-611fa37935b4" alt="OPay" width="180"></td>
    <td><img src="https://github.com/user-attachments/assets/b93a09b0-2cb6-4ae9-8239-cf7efe5f8499" alt="Xiaomi" width="180"></td>
  </tr>
</table>
</div>

- [DevEco Studio](https://developer.huawei.com/consumer/cn/deveco-studio/) --- 华为HarmonyOS的IDE，Kea2用于提升其自动化质量检测工具AppAnalyzer。

- [WeChat Payment's UAT]() --- 微信支付内部测试平台（通过从系统规格综合性质实现全自动基于性质的测试）

- [ByteDance's Fastbot](https://github.com/bytedance/Fastbot_Android)

- [WeChat's iExplorer]() --- 微信内部测试平台（带有交互式UI工具以简化脚本编写）

- [OPay Business](https://play.google.com/store/apps/details?id=team.opay.pay.merchant.service) --- 一款金融支付App（每日活跃用户2000万）。OPay使用Kea2对POS机和移动设备进行回归测试。

- [Xiaomi]() --- 将Kea2与pytest集成，形成独立插件融入小米内部工具链，并与其内部自动化遍历测试工具结合使用。

[**👉 点击此处查看大家都在用Kea2解决什么问题**](docs/user_cases_cn.md)

如果你也在使用Kea2，欢迎联系我们并反馈你的意见和问题。

## 设计与展望

**Kea2当前工作流程基于3个开源项目：**
- [unittest](https://docs.python.org/3/library/unittest.html) 作为测试框架管理脚本；
- [uiautomator2](https://github.com/openatx/uiautomator2) 作为UI测试驱动；
- [Fastbot](https://github.com/bytedance/Fastbot_Android) 作为后端自动化UI测试工具。

Kea2的若干关键特性受到**[Hypothesis](https://github.com/HypothesisWorks/hypothesis)**（Python基于性质的测试框架）的启发。

**未来，Kea2计划支持：**
- [pytest](https://docs.pytest.org/en/stable/)，另一款流行的Python测试框架；
- [Appium](https://github.com/appium/appium)、[Hypium](https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/hypium-python-guidelines)（针对HarmonyOS/Open Harmony）；
- 其他任何自动化UI测试工具（不限于Fastbot）


## 安装

运行环境：
- 支持Windows、MacOS和Linux
- python 3.8+，Android 5.0~16.0（已安装Android SDK）
- **关闭本机代理对 `localhost` 的影响**（部分 VPN/代理会影响 u2）。可将 `localhost` 加入直连白名单，或临时关闭 VPN。（特性 2 与 3 必需）

通过 `pip` 安装Kea2：
```bash
python3 -m pip install kea2-python
```

通过运行以下命令查看Kea2的选项：
```bash
kea2 -h
```

如果之前已安装Kea2，升级到最新版本：
```bash
python3 -m pip install -U kea2-python
```
> 如果你使用清华、USTC等镜像站点，可能会升级失败，因为这些站点可能尚未同步最新版本。此时，你可以尝试手动指定最新版本安装，或直接使用官方PyPI源：`pip install kea2-python -i https://pypi.org/simple`。

升级到指定版本（例如1.0.0）：
```bash
python3 -m pip install -U kea2-python==1.0.0
```

在你偏好的工作目录初始化Kea2：
```python
kea2 init
```

> 如果是首次运行Kea2，此步骤必需。升级后也建议重新执行此步骤，以确保新配置生效。


## 快速测试

Kea2连接并运行于Android设备。建议先做快速测试以确保Kea2与你的设备兼容。

1. 连接一台真实Android设备或Android模拟器，并运行 `adb devices` 确认设备已被识别。

2. 运行 `quicktest.py` 测试示例应用 `omninotes`（在Kea2仓库中以 `omninotes.apk` 发布）。`quicktest.py`脚本会自动安装并短时间测试此示例应用。

运行快速测试：
```bash
python3 quicktest.py
```

> 快速测试会自动下载 `omninotes.apk`。如果下载失败，请从Kea2仓库根目录复制 `omninotes.apk` 到当前工作目录，再次执行快速测试命令。

若能看到应用 `omninotes` 成功运行并被测试，说明Kea2正常工作！  
否则请协助[提交错误报告](https://github.com/ecnusse/Kea2/issues)，并附上错误信息。谢谢！


## 特性 1（运行基础版Fastbot：查找稳定性错误并获得 kea2 测试报告）

利用Fastbot的全部能力对你的App进行压力测试，查找*稳定性错误*（即*崩溃错误*）；
同时，你可以获得由Kea2提供的测试报告，了解测试过程中的App行为和发现的错误。

```bash
kea2 run -p it.feio.android.omninotes.alpha --running-minutes 10
```

如需了解各选项含义，请参见我们的[用户手册](/docs/manual_cn.md#启动-kea2)。

> 使用方式与原始Fastbot的[shell命令](https://github.com/bytedance/Fastbot_Android?tab=readme-ov-file#run-fastbot-with-shell-command)相似。

查看更多选项请使用：
```bash
kea2 run -h
```

## 特性 2（运行增强版Fastbot：自定义测试场景\事件序列\黑白控件）

在运行Fastbot等自动化UI测试工具测试你的App时，你可能会发现某些特定UI页面或功能难以到达或被覆盖，原因是Fastbot对你的App缺乏了解。令人欣慰的是，脚本测试擅长解决此类问题。特性 2 中，Kea2支持编写小脚本来指导Fastbot探索我们期望的任意页面，也能使用类似的小脚本在测试过程中屏蔽特定控件。

在Kea2中，一个脚本包含两部分：
-  **前置条件(precondition)：** 指定何时执行脚本。
- **交互场景：** 脚本中各个测试方法指定的交互逻辑，用以到达预期位置。

### 简单示例

假设`Privacy`是一个在自动化UI测试中难以到达的页面，而Kea2可以轻松指导Fastbot进入此页面。

```python
    @prob(0.5)
    # precondition: 当处于页面 `Home`
    @precondition(lambda self: 
        self.d(text="Home").exists
    )
    def test_goToPrivacy(self):
        """
        通过打开`Drawer`，点击`Settings`选项，再点击`Privacy`来引导Fastbot进入`Privacy`页面。
        """
        self.d(description="Drawer").click()
        self.d(text="Settings").click()
        self.d(text="Privacy").click()
```

- 通过装饰器`@precondition`指定前置条件——当处于`Home`页面。  
此处`Home`页面是`Privacy`页面的入口，且Fastbot能轻松到达`Home`页面。脚本将在处于`Home`页面时被激活，这是借助于唯一控件`Home`是否存在来检测的。  
- 在脚本的测试方法`test_goToPrivacy`中，指定交互逻辑（打开`Drawer`，点击`Settings`，点击`Privacy`）来引导Fastbot进入`Privacy`页面。  
- 使用装饰器`@prob`指定概率（本例中为50%），当处于`Home`页面时有50%的概率进行引导，从而允许Fastbot仍有机会探索其它页面。

你可以在脚本文件`quicktest.py`中找到完整示例，使用命令 `kea2 run` 在Fastbot上执行此脚本：

```bash
# 启动Kea2并加载单个脚本 quicktest.py。
kea2 run -p it.feio.android.omninotes.alpha --running-minutes 10 propertytest discover -p quicktest.py
```

## 特性 3（运行增强版Fastbot：加入自动断言）

Kea2支持在运行Fastbot时自动断言，用以发现*逻辑错误*（即*非崩溃错误*）。为此，你可以在脚本中添加断言。断言失败时，即发现了可能的功能性错误。

特性 3 的脚本包含三部分：

- **前置条件(precondition)：** 何时执行脚本。
- **交互场景：** 脚本测试方法中的交互逻辑。
- **断言(Assertion)：** 预期的App行为。

### 示例

在一个社交应用中，消息发送是常见功能。在消息发送页面，当输入框不为空（即有输入内容）时，`send`按钮应始终出现。

<div align="center">
    <img src="docs/images/socialAppBug.png" style="border-radius: 14px; width:30%; height:40%;"/>
</div>

<div align="center">
    预期行为（上图）和错误行为（下图）。
</div>
​    

针对上述一直应保持的性质，可编写以下脚本验证功能正确性：当消息发送页有`input_box`控件时，输入任意非空字符串后，断言`send_button`控件应始终存在。

```python
    @precondition(
        lambda self: self.d(description="input_box").exists
    )
    def test_input_box(self):

        # 生成一个随机非空字符串（这也是基于性质的测试，通过输入随机文本！）
        from hypothesis.strategies import text, ascii_letters
        random_str = text(alphabet=ascii_letters).example()

        # 将该非空字符串输入到输入框
        self.d(description="input_box").set_text(random_str)

        # 检查发送按钮是否存在
        assert self.d(description="send_button").exists

        # 我们甚至可以做更多断言，例如，
        #       输入字符串应成功显示在消息发送页面上
        assert self.d(text=random_str).exists
```
> 这里使用了[hypothesis](https://github.com/HypothesisWorks/hypothesis)生成随机文本。

你可以用类似特性 2 的命令行运行此示例。

## 测试报告

Kea2会在每次测试结束后自动生成HTML格式的测试报告。你可以在当前工作目录下的`output/`目录中找到报告。
<div align="center">
    <img style="border-radius: 14px; width: 70%; height: 70%;" src="https://github.com/user-attachments/assets/83a30d44-1884-4098-8062-9bab62bfdb19" />
</div>

#### 测试报告示例
- [单次测试报告](https://ecnusse.github.io/Kea2_sample_report/) - 由Opay提供。
- [合并测试报告（多次运行）](https://ecnusse.github.io/kea2_sample_test_report/) - 多次运行的汇总。

> 更多测试报告详情请参见[文档](docs/test_report_introduction.md)。


## Agent Skills

Kea2 在仓库的 [skills/](skills/) 目录下提供了开箱即用的 Agent Skills，支持 Claude Code、Codex、Cursor、GitHub Copilot 等客户端，用于赋能交互式测试、结果分析、定向性质生成与黑白名单快速配置。

| Skill | 目录 | 核心能力 | 是否依赖 MCP | 详细文档 |
| --- | --- | --- | --- | --- |
| **`kea2-test` & `kea2-result-analysis`** | [skills/kea2-test/](skills/kea2-test/)<br>[skills/kea2-result-analysis/](skills/kea2-result-analysis/) | 通过 Kea2 MCP 交互式确认参数、启动并跟踪单机/多机测试，自动生成带证据来源的单次或合并分析报告 | 是（`kea2-python[mcp]`） | [中文](docs/skill/kea2_test_and_analysis_cn.md) / [EN](docs/skill/kea2_test_and_analysis_en.md) |
| **`kea2-targeted-exploration`** | [skills/kea2-targeted-exploration/](skills/kea2-targeted-exploration/) | 根据用户指定的 App 功能在线探索入口、自动生成独立 Kea2 重入性质，并维护语义导航图复用已验证路径以加速后续探索 | 否（ADB + `uiautomator2`） | [中文](docs/skill/kea2_targeted_exploration_cn.md) / [EN](docs/skill/kea2_targeted_exploration_en.md) |
| **`kea2-blacklisting`** | [skills/kea2-blacklisting/](skills/kea2-blacklisting/) | 只读采集设备当前已打开页面，按用户描述自动匹配控件、区域子树或 Activity，离线校验并增量写入 `configs/widget.block.py`、`abl.strings` 或 `awl.strings` | 否（ADB + `uiautomator2`） | [中文](docs/skill/kea2_blacklisting_cn.md) / [EN](docs/skill/kea2_blacklisting_en.md) |

### 快速配置

- **使用基于 MCP 的 Skill（`kea2-test` & `kea2-result-analysis`）**：需在 Python 3.10+ 环境中安装 MCP 依赖，并按 [MCP 配置说明](kea2/mcp/README_cn.md) 连接客户端：
  ```bash
  python -m pip install "kea2-python[mcp]"
  ```
- **安装 Skill 到当前测试项目**（以 Claude Code 为例；Codex 使用 `.codex/skills/`，Cursor 使用 `.cursor/skills/`，VS Code Copilot 使用 `.github/skills/`）：
  ```text
  请从 https://github.com/ecnusse/Kea2 下载 skills/kea2-test、skills/kea2-result-analysis、skills/kea2-targeted-exploration 和 skills/kea2-blacklisting 完整目录（包含 references 和 scripts），安装到当前测试项目的 .claude/skills/ 目录下。
  ```
  安装完成后按客户端提示刷新技能或开启新会话。随后可直接输入“我想用 Kea2 进行测试”启动并分析测试，输入“某某功能没怎么测到，帮我生成增强测试的性质”触发定向探索，或输入“把当前页面里的某某按钮/区域黑掉”快速配置黑白名单。完整用法见 [docs/skill/](docs/skill/) 下对应文档。

## :blue_book: User Manual (用户手册)

Please see the [user manual](/docs/manual_en.md) for more details on how to use Kea2.

请查看[用户手册](/docs/manual_cn.md)以获取更多Kea2的详细文档。


## :mega: News & Media
- 中文博客

    - [别再苦哈哈写测试脚本了，生成它们吧！(一)](https://mp.weixin.qq.com/s/R2kLCkXpDjpa8wCX4Eidtg)

    - [别再苦哈哈写测试脚本了，生成它们吧！(二)](https://mp.weixin.qq.com/s/s4WkdstNcKupu9OP8jeOXw)

    - [别再苦哈哈写测试脚本了，生成它们吧！(三)](https://mp.weixin.qq.com/s/BjXyo-xJRmPB_sCc4pmh8g)

    - [Kea2: 当自动遍历开始 "懂业务"，移动测试会发生什么？](https://mp.weixin.qq.com/s/-lLDOm11ZZJltHwZ-UXMcQ)

-  [功能性质驱动的测试技术：下一代GUI自动化测试技术](https://appw8oh6ysg4044.xet.citv.cn/p/course/video/v_6882fa14e4b0694ca0ec0a1b) - 视频回放与 PPT @ MTSC 2025
- [2025 Let’s GoSSIP 软件安全暑期学校：Kea2（预告 #1）](https://mp.weixin.qq.com/s/8_0_GNNin8E5BqTbJU33wg)

工业界对Kea2的理解和评价（点击箭头查看详情）：

<details>
  <summary>Kea2的性质是什么含义？Kea2意义和价值是什么？</summary>

    kea2 其实是一个工具，它是python+u2+fastbot的集合体。 它本身更像是一台装好了发动机和轮子的汽车底盘。
    
    性质是苏老师他们团队提出的一个概念， 转换到测试领域的实际工作中，性质对应的是最小单位的功能（原子级功能），性质的依赖条件很少或没有，它可以自身运行。一个典型的性质就是登录，它仅仅具有输入用户名，输入密码，提交。再举个例子，给视频点个赞，也就是简单的两三步。就是一个性质。
    
    性质与kea2结合的意义是在于解决过去使用appium过重的问题。用appium去测试一个性质通常要写很多行的代码，引导界面到达性质的位置。但使用kea2，就只需要编写性质，如何到其所在的位置是交给fastbot和它的学习算法来搞定的。 
    
    kea2另个重大的价值是，它解决了上述思想所需要的技术支撑，比appium更轻量的UI编写方式，fastbot编写性质的能力不足，以及无法编写逻辑和断言。整体上是保留了fastbot以往的优秀品质，完善了其不足和短板。
    
    简而言之，需要做传统的编排型的功能测试，仍然使用appium，使用kea2也行，但你感觉不到它的价值。本身有需要做混沌测试，模糊测试，兼容性测试。那么强烈，强烈推荐kea2。kea2更偏探索性测试而非编排型。
</details>

<details>
  <summary>kea2组成是什么？kea2的核心作用？kea2做了什么？</summary>

kea2 组成：

    fastbot  --  fuzz测试引擎，负责跑路。
    u2 -- 负责进行业务空间的操作。与使用selenium，appium，没什么区别。
    python --  u2的操作，逻辑的编写，定制化的实现。

kea2的核心作用：

    提供了条件触发器。 在FB跑路的时候，会不停遍历条件触发器，一旦触发，挂起FB，开始执行触发器指定的 ui test 及 assert。执行完毕，继续切回FB跑路。

kea2做了什么：

    替换了FB的条件触发功能。
    替换了FB的黑名单，黑控件功能。
    替换了FB剪枝功能。
    增加了多元化的元素空间操作能力。
    增加了fuzz测试中的 逻辑设定。
    增加了断言能力。
    增加了元素操作能力。
</details>


## Kea2相关论文

- [Kea2: Practical Property-based Testing for Mobile Apps](https://dl.acm.org/doi/10.1145/3803437.3806416). FSE 2026.
- [General and Practical Property-based Testing for Android Apps](https://dl.acm.org/doi/10.1145/3691620.3694986). ASE 2024.
- [Model-guided Property-based Testing of WeChat Pay at Billion-user Scale](). ASE 2026.
- [PropGen: Automated Property Generation for Property-Based Testing of Mobile Apps](). ASE 2026.
- [An Empirical Study of Functional Bugs in Android Apps](https://dl.acm.org/doi/10.1145/3597926.3598138). ISSTA 2023.
- [Fastbot2: Reusable Automated Model-based GUI Testing for Android Enhanced by Reinforcement Learning](https://dl.acm.org/doi/10.1145/3551349.3559505). ASE 2022.
- [Guided, Stochastic Model-Based GUI Testing of Android Apps](https://dl.acm.org/doi/10.1145/3106237.3106298). ESEC/FSE 2017.

## 引用本文

```bibtex
@inproceedings{10.1145/3803437.3806416,
  author = {Liang, Xixian and Peng, Cheng and Ma, Bo and Shen, Xiangchen and Xiong, Yiheng and Su, Ting},
  title = {Kea2: Practical Property-based Testing for Mobile Apps},
  year = {2026},
  isbn = {9798400726361},
  publisher = {Association for Computing Machinery},
  address = {New York, NY, USA},
  url = {https://doi.org/10.1145/3803437.3806416},
  doi = {10.1145/3803437.3806416},
  abstract = {Validating functional correctness of mobile apps is challenging for manual testing and automated UI testing (limited to simple crashing bugs). Property-based testing is promising to tackle this challenge given functional properties. To this end, we introduce Kea2, a practical property-based testing tool for apps: (1) specifying properties in Python with enough flexibility and expressiveness; and (2) reusing existing GUI fuzzing techniques to support effective property checking. Indeed, Kea2 can find functional (logic) bugs in real-world apps. Kea2 has been open-sourced at https://github.com/ecnusse/Kea2 (a demo video: https://youtu.be/HS4rTCcaSPE), and received positive feedback for its usability and features.},
  booktitle = {Proceedings of the 34th ACM International Conference on the Foundations of Software Engineering},
  pages = {182--186},
  numpages = {5},
  location = {Concordia University, Montreal, QC, Canada},
  series = {FSE Companion '26}
}

@inproceedings{10.1145/3691620.3694986,
  author = {Xiong, Yiheng and Su, Ting and Wang, Jue and Sun, Jingling and Pu, Geguang and Su, Zhendong},
  title = {General and Practical Property-based Testing for Android Apps},
  year = {2024},
  isbn = {9798400712487},
  publisher = {Association for Computing Machinery},
  address = {New York, NY, USA},
  url = {https://doi.org/10.1145/3691620.3694986},
  doi = {10.1145/3691620.3694986},
  abstract = {Finding non-crashing functional bugs for Android apps is challenging for both manual testing and automated GUI testing techniques. This paper introduces and designs a general and practical testing technique based on the idea of property-based testing for finding such bugs. Specifically, our technique incorporates (1) a property description language (PDL) to allow specifying desired app properties, and (2) two exploration strategies as the input generators for effectively validating the properties. We implemented our technique as a tool named Kea and evaluated it on 124 historical bugs from eight real-world, popular Android apps. Our evaluation shows that our PDL can specify all the app properties violated by these historical bugs, demonstrating its generability for finding functional bugs. Kea successfully found 66 (68.0\%) and 92 (94.8\%) of the 97 historical bugs in scope under the two exploration strategies, demonstrating its practicability. Moreover, Kea found 25 new functional bugs on the latest versions of these eight apps, given the specified properties. To date, all these bugs have been confirmed, and 21 have been fixed. In comparison, prior state-of-the-art techniques found only 13 (13.4\%) historical bugs and 1 new bug. We have made all the artifacts publicly available at https://github.com/ecnusse/Kea.},
  booktitle = {Proceedings of the 39th IEEE/ACM International Conference on Automated Software Engineering},
  pages = {53--64},
  numpages = {12},
  keywords = {property-based testing, Android app testing, non-crashing functional bugs},
  location = {Sacramento, CA, USA},
  series = {ASE '24}
}
```


## 联系我们

请联系梁希贤，邮箱 [xixian@stu.ecnu.edu.cn](xixian@stu.ecnu.edu.cn)，并附上你的微信号或二维码，以便邀请加入微信群。也可联系马搏([boma@stu.ecnu.edu.cn](boma@stu.ecnu.edu.cn))，彭程([pengcheng@stu.ecnu.edu.cn](pengcheng@stu.ecnu.edu.cn))，黄宇阳([huangyuyang@stu.ecnu.edu.cn](huangyuyang@stu.ecnu.edu.cn))。

当然，我们也在GitHub上随时欢迎你的问题和反馈。

**来自企业或高校？** 如果你的组织正在使用或评估 Kea2，欢迎点击链接或者扫描二维码填写一份简短的表单，以便我们更好地支持你。

表单链接：<https://sy8pzmhmun.feishu.cn/share/base/form/shrcn5An36fzPzPEZsZ7mzSCE4b>

<div align="center">
    <img src="https://github.com/user-attachments/assets/8227c18f-d939-4006-99ec-fecb45e75d2e" alt="Kea2 报名表单二维码" style="border-radius: 14px; width: 20%; height: 20%;"/>
</div>


### 维护者/贡献者

Kea2由[ecnusse](https://github.com/ecnusse)团队积极开发与维护：

- [Xixian Liang](https://xixianliang.github.io/resume/) ([@XixianLiang][])
- [Bo Ma](https://github.com/majuzi123) ([@majuzi123][])
- [Cheng Peng](https://github.com/Drifterpc) ([@Drifterpc][])
- [Yuyang Huang](https://github.com/YuYoungG) ([@YuYoungG][])
- [Ting Su](https://tingsu.github.io/) ([@tingsu][])

[@XixianLiang]: https://github.com/XixianLiang
[@majuzi123]: https://github.com/majuzi123
[@Drifterpc]: https://github.com/Drifterpc
[@YuYoungG]: https://github.com/YuYoungG
[@tingsu]: https://github.com/tingsu

[Zhendong Su](https://people.inf.ethz.ch/suz/), [Yiheng Xiong](https://xyiheng.github.io/), [Xiangchen Shen](https://xiangchenshen.github.io/), [Mengqian Xu](https://mengqianx.github.io/), [Haiying Sun](https://faculty.ecnu.edu.cn/_s43/shy/main.psp), [Jingling Sun](https://jinglingsun.github.io/), [Jue Wang](https://cv.juewang.info/), [Geguang Pu]()也积极参与并对项目贡献良多！

Kea2还获得多位工业界专家的宝贵建议和经验分享，感谢字节跳动（[Zhao Zhang](https://github.com/zhangzhao4444)、Fastbot团队的Yuhui Su）、OPay（Tiesong Liu）、微信（Haochuan Lu，Yuetang Deng）、华为、小米等多方支持，致敬！

### 成为贡献者！

Kea2是一个开源项目，欢迎更多贡献者加入！

详情请参见[开发者指南](DEVELOP.md)。

## Star History

<a href="https://www.star-history.com/?repos=ecnusse%2FKea2&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=ecnusse/Kea2&type=date&theme=dark&legend=top-left&sealed_token=xTcIgy9M4-i1Mr8zkwwExXKPfdDt_DgnpqzwY0RmpjKOULbHx7gXFOS1TTK2hBEvOCP4eVjjyu2ALDTuY9_d8DJPNcJGOv9q76oThj3i4WGYlbmg_aWRYhhDTScCnclZ0rwnz6XxeRaUE9dr_VBXz-GUctDCChip2TlhLfqNuMordyyLufyORBbeC7T9" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=ecnusse/Kea2&type=date&legend=top-left&sealed_token=xTcIgy9M4-i1Mr8zkwwExXKPfdDt_DgnpqzwY0RmpjKOULbHx7gXFOS1TTK2hBEvOCP4eVjjyu2ALDTuY9_d8DJPNcJGOv9q76oThj3i4WGYlbmg_aWRYhhDTScCnclZ0rwnz6XxeRaUE9dr_VBXz-GUctDCChip2TlhLfqNuMordyyLufyORBbeC7T9" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=ecnusse/Kea2&type=date&legend=top-left&sealed_token=xTcIgy9M4-i1Mr8zkwwExXKPfdDt_DgnpqzwY0RmpjKOULbHx7gXFOS1TTK2hBEvOCP4eVjjyu2ALDTuY9_d8DJPNcJGOv9q76oThj3i4WGYlbmg_aWRYhhDTScCnclZ0rwnz6XxeRaUE9dr_VBXz-GUctDCChip2TlhLfqNuMordyyLufyORBbeC7T9" />
 </picture>
</a>

[^1]: 不少UI自动化测试工具提供了“自定义事件序列”能力（如[Fastbot](https://github.com/bytedance/Fastbot_Android/blob/main/handbook-cn.md#%E8%87%AA%E5%AE%9A%E4%B9%89%E4%BA%8B%E4%BB%B6%E5%BA%8F%E5%88%97) 和[AppCrawler](https://github.com/seveniruby/AppCrawler)），但在实际使用中存在不少问题，如自定义能力有限、使用不灵活等。此前不少Fastbot用户抱怨过其“自定义事件序列”在使用中的问题，如[#209](https://github.com/bytedance/Fastbot_Android/issues/209), [#225](https://github.com/bytedance/Fastbot_Android/issues/225), [#286](https://github.com/bytedance/Fastbot_Android/issues/286)等。

[^2]: 在UI自动化测试过程中支持自动断言是一个很重要的能力，但几乎没有测试工具提供这样的能力。我们注意到[AppCrawler](https://ceshiren.com/t/topic/15801/5)的开发者曾经希望提供一种断言机制，得到了用户的热切响应，不少用户从21年就开始催更，但始终未能实现。
