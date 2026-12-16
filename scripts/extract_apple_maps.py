#!/usr/bin/env python3
"""Extract place records from an Apple Maps guide page or place URL."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen


UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15"
)


class PlaceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.places: list[dict[str, str]] = []
        self._current: dict[str, str] | None = None
        self._in_name = False
        self._name_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key: value or "" for key, value in attrs}
        classes = set(attr.get("class", "").split())

        if tag == "a" and "mw-place-link" in classes:
            self._current = {
                "apple_url": html.unescape(attr.get("href", "")),
                "ref": attr.get("data-ref", ""),
                "name_en": "",
            }
            return

        if self._current is not None and tag == "div" and "mw-collection-place-name" in classes:
            self._in_name = True
            self._name_parts = []

    def handle_data(self, data: str) -> None:
        if self._in_name:
            self._name_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "div" and self._in_name:
            if self._current is not None:
                self._current["name_en"] = " ".join("".join(self._name_parts).split())
            self._in_name = False
            self._name_parts = []
            return

        if tag == "a" and self._current is not None:
            self.places.append(self._current)
            self._current = None


def read_source(source: str) -> tuple[str, str]:
    if source.startswith(("http://", "https://")):
        request = Request(source, headers={"User-Agent": UA})
        with urlopen(request, timeout=30) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            return response.read().decode(charset, errors="replace"), source

    path = Path(source).expanduser()
    return path.read_text(encoding="utf-8", errors="replace"), str(path)


def source_title(page: str, source_url: str) -> str:
    match = re.search(r"<title>(.*?)</title>", page, re.S | re.I)
    if not match:
        return ""
    title = html.unescape(re.sub(r"<[^>]+>", "", match.group(1))).strip()
    for suffix in (" - Apple Maps", " - Apple 地图"):
        title = title.removesuffix(suffix)
    return title.strip()


def expected_count(page: str) -> int | None:
    patterns = [
        r'data-place-count="(\d+)"',
        r'"(?:description|og:description)"[^>]*content="(\d+) places?"',
        r">(\d+) places?<",
    ]
    for pattern in patterns:
        match = re.search(pattern, page, re.I)
        if match:
            return int(match.group(1))
    return None


def secondary_names(page: str) -> list[str]:
    pattern = r'"secondaryName":\{"locale":"[^"]*","stringValue":"((?:\\.|[^"\\])*)"\}'
    values = []
    for match in re.finditer(pattern, page):
        raw = match.group(1)
        try:
            values.append(json.loads(f'"{raw}"'))
        except json.JSONDecodeError:
            values.append(html.unescape(raw))
    return values


def query_value(url: str, key: str) -> str:
    values = parse_qs(urlparse(url).query).get(key, [])
    return values[0] if values else ""


def enrich_place(place: dict[str, str]) -> dict[str, str]:
    url = place.get("apple_url", "")
    coordinate = query_value(url, "coordinate")
    if not coordinate and query_value(url, "ll"):
        coordinate = query_value(url, "ll")

    result = dict(place)
    result["name_en"] = place.get("name_en") or query_value(url, "name")
    result["name_zh"] = place.get("name_zh", "")
    result["name"] = result["name_zh"] or result["name_en"]
    result["address"] = query_value(url, "address")
    result["coordinate"] = coordinate
    result["place_id"] = query_value(url, "place-id")
    if coordinate and "," in coordinate:
        lat, lng = coordinate.split(",", 1)
        result["lat"] = lat.strip()
        result["lng"] = lng.strip()
    else:
        result["lat"] = ""
        result["lng"] = ""
    return result


def extract(page: str, source: str) -> dict:
    parser = PlaceParser()
    parser.feed(page)
    places = [enrich_place(item) for item in parser.places]

    names = secondary_names(page)
    if len(names) == len(places):
        for place, name in zip(places, names):
            place["name_zh"] = name
            place["name"] = name or place["name_en"]

    if not places:
        url_name = query_value(source, "name")
        url_coordinate = query_value(source, "coordinate") or query_value(source, "ll")
        if url_name or url_coordinate:
            places = [
                enrich_place(
                    {
                        "apple_url": source,
                        "ref": "",
                        "name_en": url_name,
                        "name_zh": "",
                    }
                )
            ]

    for index, place in enumerate(places, start=1):
        place["order"] = str(index)

    expected = expected_count(page)
    complete = expected is None or len(places) >= expected
    warning = ""
    if not complete:
        warning = (
            "Apple Maps may lazy-load guide entries. Scroll the guide in a browser "
            "until all places are rendered, save the rendered HTML, and rerun this "
            "script on that file."
        )

    return {
        "source": source,
        "source_title": source_title(page, source),
        "expected_count": expected,
        "extracted_count": len(places),
        "complete": complete,
        "warning": warning,
        "places": places,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="Apple Maps URL or saved HTML file")
    parser.add_argument("--out", help="Write JSON to this path")
    args = parser.parse_args()

    try:
        page, source = read_source(args.source)
    except Exception as exc:
        print(f"failed to read source: {exc}", file=sys.stderr)
        return 1

    result = extract(page, source)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).expanduser().write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
