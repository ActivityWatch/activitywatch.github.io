#!/usr/bin/env python3
"""Fail if any <script type="application/ld+json"> block in the built site is invalid JSON.

Search engines silently drop structured data that does not parse, so a broken
block only shows up as a lost rich result. Run after `make build`:

    python3 scripts/check_jsonld.py _site
"""

import json
import sys
from html.parser import HTMLParser
from pathlib import Path

LDJSON_TYPE = "application/ld+json"


def _reject_constant(name: str) -> None:
    # json.loads accepts NaN/Infinity by default; they are not valid JSON.
    raise ValueError(f"{name} is not valid JSON")


class _LDJSONExtractor(HTMLParser):
    """Collect the text of every <script type="application/ld+json"> block.

    Attribute values are read by the HTML parser, so whitespace around `=`,
    unquoted values, mixed-case names and unrelated `data-type` attributes are
    all handled the way a browser handles them.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.blocks: list[str] = []
        self._buffer: list[str] | None = None
        self.unclosed = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "script":
            return
        if self._buffer is not None:
            # A previous script was never closed; keep what we collected.
            self._flush()
        script_type = next(
            (value for name, value in attrs if name.lower() == "type"), None
        )
        if script_type and script_type.strip().lower() == LDJSON_TYPE:
            self._buffer = []

    def handle_data(self, data: str) -> None:
        if self._buffer is not None:
            self._buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script":
            self._flush()

    def close(self) -> None:
        super().close()
        # Whether HTMLParser hands over the text of an unclosed script depends on
        # the Python version, so report the missing tag instead of that text.
        self.unclosed = self._buffer is not None
        self._buffer = None

    def _flush(self) -> None:
        if self._buffer is not None:
            self.blocks.append("".join(self._buffer))
            self._buffer = None


def _parse(html: str) -> _LDJSONExtractor:
    parser = _LDJSONExtractor()
    parser.feed(html)
    parser.close()
    return parser


def ldjson_blocks(html: str) -> list[str]:
    """Return the text of every closed JSON-LD block in `html`, in document order."""
    return _parse(html).blocks


def check_html(html: str) -> list[str]:
    """Return one error message per ld+json block that is unclosed or fails to parse."""
    parsed = _parse(html)
    errors = []
    for i, block in enumerate(parsed.blocks):
        try:
            json.loads(block, parse_constant=_reject_constant)
        except ValueError as e:  # JSONDecodeError is a ValueError subclass
            errors.append(f"block {i}: {e}")
    if parsed.unclosed:
        errors.append(f"block {len(parsed.blocks)}: missing </script>")
    return errors


def main(site: Path) -> int:
    pages = sorted(site.rglob("*.html"))
    if not pages:
        print(f"No HTML files under {site}", file=sys.stderr)
        return 1
    failed = blocks = 0
    for page in pages:
        html = page.read_text(encoding="utf-8", errors="replace")
        page_blocks = ldjson_blocks(html)
        blocks += len(page_blocks)
        for err in check_html(html):
            failed += 1
            print(f"{page}: {err}", file=sys.stderr)
    print(f"Checked {blocks} JSON-LD blocks in {len(pages)} pages: {failed} invalid")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "_site")))
