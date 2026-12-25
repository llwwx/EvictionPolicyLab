# EvictionPolicyLab

**Replay deterministic context eviction against measured budgets.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

At each event add/remove chunks, then evict optional chunks from lowest priority (oldest insertion first) until capacity fits. Compare the exact expected retained IDs to logged retained IDs and identify protected-budget infeasibility.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
evictionpolicylab examples/clean.json
evictionpolicylab examples/flagged.json --json
```

Or run without installing: `python evictionpolicylab.py examples/clean.json`.

## Input contract

budget integer; events: {id, add:[{id,tokens,priority,pinned}], remove:[IDs], observed:[IDs]}; IDs never reused after insertion; priority higher=more important; observed order irrelevant. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from evictionpolicylab import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
events: 2
failed_events: 0
final_tokens: 8
exit: 0
```
### Flagged fixture

```text
events: 2
failed_events: 1
final_tokens: 8
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Implements a declared deterministic greedy policy, not semantic selection or globally optimal utility. Eviction is permanent until a new uniquely identified chunk is added.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
