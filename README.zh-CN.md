<div align="center">

<img src="assets/banner.zh-CN.svg" alt="EvictionPolicyLab · 再次访问 a 后它成为较新的片段，b 被淘汰" width="100%">

**回放上下文淘汰日志，检查固定片段、高优先级片段与近期访问的内容是否按预期保留。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/EvictionPolicyLab/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

同优先级片段中，一次读取就可能改变淘汰对象。调整预算前可先对照事件轨迹与实际留存结果。

## 一分钟上手 · 一次访问改变了被淘汰的片段

片段 `a` 和 `b` 占满 4 个 token。插入 `c` 前刚读过 `a`。在顶层设置 `"tie_break":"least_recent"`，第二次事件填写 `"touch":["a"]`，即可解释为什么淘汰 `b`。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python evictionpolicylab.py examples/recent_access.json --json
```

[完整输入](examples/recent_access.json) · [完整报告](examples/recent_access.report.json) · 退出码 `0` · `details.events[1].eviction_trace`

```json
[{"id": "b", "priority": 1, "last_access": 2, "freed_tokens": 2}]
```

每次事件先移除片段，再按顺序访问仍活跃的 ID，然后新增片段并执行淘汰。重复访问也计数。优先级先于访问时间，同优先级时淘汰最久未访问的片段，固定片段始终保留。`last_access` 是从 1 开始、随新增和访问递增的逻辑序号。默认 `oldest` 按插入顺序处理，不接受访问事件。

<img src="assets/demo.zh-CN.svg" alt="recent_access.json 的终端结果及退出码 0" width="100%">

## 为什么用 EvictionPolicyLab

- 固定内容被移除。
- 同优先级的旧条目意外留存。
- 受保护内容超出容量。

<img src="assets/concept.zh-CN.svg" alt="再次访问 a 后它成为较新的片段，b 被淘汰" width="100%">

队列从**最早访问**排到**最近访问**。读取 `a` 后它移到 `b` 后面。加入 `c` 时，最后访问序号为 2 的 `b` 被淘汰，腾出两个词元。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python evictionpolicylab.py examples/clean.json
python -m pip install .
evictionpolicylab examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
evictionpolicylab examples/flagged.json
```

## 工作原理

超过预算时，从优先级最低的未固定块开始淘汰。同级默认先淘汰最早加入的块。把保留 ID 与 `observed` 作为集合比较。缺少或多出 ID、固定块自身超出预算都会导致检查失败。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from evictionpolicylab import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["events"][1]["observed"] = ["old", "new"]
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "events": 2,
  "failed_events": 1,
  "final_tokens": 8
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
evictionpolicylab examples/clean.json --json > report.json
```

## 输入与输出

整数 `budget` 取 0 至 10⁹。非空列表 `events` 中每项需有唯一 `id` 和 `remove`、`add`、`observed` 三个列表。只能移除当前有效的 ID。新增块需有全新 `id`、1 至 10⁹ 的整数 `tokens`、−10⁹ 至 10⁹ 的整数 `priority` 和布尔值 `pinned`。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `budget` | `8` | `8` |
| `events` | 数组 (2) | 数组 (2) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `events` | `2` | `2` |
| `failed_events` | `0` | `1` |
| `final_tokens` | `8` | `8` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
evictionpolicylab [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

已移除或淘汰的 ID 在后续事件中也不能复用。此确定性贪心回放不推断文本价值，也不保证得到全局最优选择。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
