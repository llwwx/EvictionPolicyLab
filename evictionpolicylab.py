"""Local-first project analysis and CLI."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "EvictionPolicyLab"
TAGLINE = "Replay deterministic context eviction against measured budgets."


def analyze(data, base_dir):
    budget = integer(data["budget"], 0, 10**9)
    active = {}
    used_ids = set()
    event_ids = set()
    seq = 0
    out = []
    fail = 0

    def ids(x):
        if (
            not isinstance(x, list)
            or any(not isinstance(k, str) or not k for k in x)
            or len(set(x)) != len(x)
        ):
            raise ValueError("invalid ID list")
        return set(x)

    for e in rows(data, "events"):
        eid = e["id"]
        if not isinstance(eid, str) or not eid or eid in event_ids:
            raise ValueError("invalid event")
        event_ids.add(eid)
        removed = ids(e["remove"])
        if not removed <= active.keys():
            raise ValueError("remove of inactive chunk")
        for k in removed:
            del active[k]
        for r in rows(e, "add"):
            k = r["id"]
            size = integer(r["tokens"], 1, 10**9)
            priority = integer(r["priority"], -(10**9), 10**9)
            p = r["pinned"]
            if not isinstance(k, str) or not k or k in used_ids or not isinstance(p, bool):
                raise ValueError("invalid chunk")
            used_ids.add(k)
            seq += 1
            active[k] = (size, priority, seq, p)
        total = sum(v[0] for v in active.values())
        evicted = []
        for k in sorted(
            (k for k, v in active.items() if not v[3]),
            key=lambda k: (active[k][1], active[k][2], k),
        ):
            if total <= budget:
                break
            total -= active.pop(k)[0]
            evicted.append(k)
        observed = ids(e["observed"])
        expected = set(active)
        overflow = max(0, total - budget)
        missing = sorted(expected - observed)
        unexpected = sorted(observed - expected)
        passed = not (missing or unexpected or overflow)
        fail += not passed
        out.append(
            {
                "event": eid,
                "expected": sorted(expected),
                "evicted": evicted,
                "missing": missing,
                "unexpected": unexpected,
                "used_tokens": total,
                "pinned_overflow": overflow,
                "pass": passed,
            }
        )
    if not out:
        raise ValueError("need events")
    return report(
        not fail,
        {"events": len(out), "failed_events": fail, "final_tokens": out[-1]["used_tokens"]},
        {"events": out},
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
