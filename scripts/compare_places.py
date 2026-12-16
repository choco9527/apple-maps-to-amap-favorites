#!/usr/bin/env python3
"""Compare extracted source names with the names visible in an Amap folder."""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return re.sub(r"[\s·・,，.。:：;；()（）\[\]【】{}<>《》\"'“”‘’/\\|+\\-—_~!！?？]+", "", value)


def load_source(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "places" in data:
        records = data["places"]
    elif isinstance(data, list):
        records = data
    else:
        raise ValueError("source JSON must be a list or contain a places list")

    names = []
    for record in records:
        if isinstance(record, str):
            names.append(record)
        elif isinstance(record, dict):
            names.append(str(record.get("name_zh") or record.get("name") or record.get("title") or ""))
        else:
            names.append("")
    return [name for name in names if name.strip()]


def load_actual(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("names") or data.get("places") or []
        names = []
        for item in data:
            if isinstance(item, str):
                names.append(item)
            elif isinstance(item, dict):
                names.append(str(item.get("name") or item.get("title") or ""))
        return [name for name in names if name.strip()]
    return [line.strip() for line in text.splitlines() if line.strip()]


def match_names(source: list[str], actual: list[str], threshold: float) -> dict:
    remaining = list(actual)
    matched: list[dict] = []
    fuzzy: list[dict] = []
    missing: list[str] = []

    for name in source:
        normalized = normalize(name)
        exact = next((item for item in remaining if normalize(item) == normalized), None)
        if exact is not None:
            remaining.remove(exact)
            matched.append({"source": name, "actual": exact})
            continue

        scored = sorted(
            (
                (difflib.SequenceMatcher(None, normalized, normalize(item)).ratio(), item)
                for item in remaining
            ),
            reverse=True,
        )
        if scored and scored[0][0] >= threshold:
            score, candidate = scored[0]
            remaining.remove(candidate)
            fuzzy.append({"source": name, "actual": candidate, "score": round(score, 3)})
        else:
            missing.append(name)

    return {
        "source_count": len(source),
        "actual_count": len(actual),
        "matched": matched,
        "fuzzy": fuzzy,
        "missing": missing,
        "extra": remaining,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_json", help="Output from extract_apple_maps.py")
    parser.add_argument("actual_names", help="Text or JSON file containing Amap folder names")
    parser.add_argument("--threshold", type=float, default=0.82)
    parser.add_argument("--out", help="Write comparison JSON to this path")
    args = parser.parse_args()

    try:
        source = load_source(Path(args.source_json).expanduser())
        actual = load_actual(Path(args.actual_names).expanduser())
    except Exception as exc:
        print(f"failed to read inputs: {exc}", file=sys.stderr)
        return 1

    result = match_names(source, actual, args.threshold)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).expanduser().write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
