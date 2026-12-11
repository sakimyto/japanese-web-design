"""Measure the contract against this checkout. Exit 0 = met, 1 = finding, 2 = unverified."""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]


def observe():
    catalog = json.loads((ROOT / 'catalog.json').read_text())
    sources = {s['id'] for s in catalog['sources']}
    rules = [rule for section in catalog['sections'] for rule in section['rules']]
    return [bool(sources and rules), sum(source not in sources for rule in rules for source in rule['sources'])]


def main():
    expected = [True, 0]
    run = "/".join(filter(None, (os.getenv("GITHUB_SHA"), os.getenv("GITHUB_RUN_ID"), os.getenv("GITHUB_RUN_ATTEMPT")))) or "local"
    record = {"rule": 'catalog.rule-sources', "run": run, "expected": expected, "replay": 'python3 .github/audit/catalog-rule-sources.py'}
    try:
        actual = observe()
        evidence = json.dumps(actual, sort_keys=True, allow_nan=False)
        passed = evidence == json.dumps(expected, sort_keys=True, allow_nan=False)
        record.update(actual=actual, status="met" if passed else "finding",
                      sha256=hashlib.sha256(evidence.encode()).hexdigest())
        code = 0 if passed else 1
    except Exception as error:
        record.update(status="unverified", reason=type(error).__name__)
        code = 2
    print(json.dumps(record, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
