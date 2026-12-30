<div align="center">

<img src="assets/banner.svg" alt="EvictionPolicyLab · A touch moves chunk a to the recent end and evicts chunk b" width="100%">

**Replay context eviction logs to check whether pinned, high-priority and recently used chunks survived as expected.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/EvictionPolicyLab/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

When two chunks have the same priority, a single read can change which one gets evicted. Compare observed survivors with the event trace before tuning the budget.

## One minute · Replaying access changes which chunk survives

Chunks `a` and `b` fill four tokens. A read of `a` precedes insertion of `c`. Set `"tie_break":"least_recent"` at the top level and `"touch":["a"]` on the second event to explain why `b` is evicted.

Run from the checkout with Python 3.11+. No install needed.

```bash
python evictionpolicylab.py examples/recent_access.json --json
```

[Input](examples/recent_access.json) · [Full report](examples/recent_access.report.json) · Exit `0` · `details.events[1].eviction_trace`

```json
[{"id": "b", "priority": 1, "last_access": 2, "freed_tokens": 2}]
```

Each event removes chunks, applies ordered touches to the remaining active IDs, adds new chunks, then evicts. Repeated touches count. Priority ranks first, with least recent access breaking ties. Pinned chunks remain protected. `last_access` is a one-based logical counter of additions and touches. Default `oldest` uses insertion order and rejects touch events.

<img src="assets/demo.svg" alt="recent_access.json · EvictionPolicyLab terminal output and exit 0" width="100%">

## Why EvictionPolicyLab?

- A pinned item disappears.
- An older tie survives unexpectedly.
- Required chunks overflow capacity.

<img src="assets/concept.svg" alt="A touch moves chunk a to the recent end and evicts chunk b" width="100%">

The queue runs from **oldest to newest**. Reading `a` moves it behind `b`. Adding `c` then frees two tokens by dropping `b`, whose last access was 2.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python evictionpolicylab.py examples/clean.json
python -m pip install .
evictionpolicylab examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
evictionpolicylab examples/flagged.json
```

## How it works

When the budget is exceeded, evict unpinned chunks starting at the lowest priority. The default tie-breaker removes the earliest insertion first. Compare the retained IDs with `observed` as sets. Missing or unexpected IDs and any overflow from pinned chunks all fail the check.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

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

Expected summary

```json
{
  "events": 2,
  "failed_events": 1,
  "final_tokens": 8
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
evictionpolicylab examples/clean.json --json > report.json
```

## Input and output

Integer `budget` ranges from 0 to 10⁹. Each entry in the nonempty `events` list needs a unique `id` and lists `remove`, `add` and `observed`. Remove only active IDs. Each addition needs a fresh `id`, integer `tokens` from 1 to 10⁹, integer `priority` from −10⁹ to 10⁹ and boolean `pinned`.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `budget` | `8` | `8` |
| `events` | array (2) | array (2) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `events` | `2` | `2` |
| `failed_events` | `0` | `1` |
| `final_tokens` | `8` | `8` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
evictionpolicylab [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Removed and evicted IDs cannot be reused, even at a later event. This deterministic greedy replay cannot infer the value of the text or guarantee a globally optimal selection.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
