"""
Parser for plain-text (.txt) files.

Splits content on blank lines (3+ newlines) to produce natural sections.
Sections longer than _MAX_CHARS_PER_SECTION are further chunked at a fixed
character boundary so downstream embedders don't receive oversized inputs.
"""
import re
from pathlib import Path
from typing import List

from .base import BaseParser, PageSection

_SECTION_BREAK = re.compile(r"\n{3,}")
_MAX_CHARS_PER_SECTION = 4000


class TxtParser(BaseParser):
    def parse(self, file_path: Path) -> List[PageSection]:
        text = file_path.read_text(encoding="utf-8", errors="replace")
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # Split on blank lines (3+ newlines); fall back to fixed-size chunks
        raw_sections = _SECTION_BREAK.split(text)
        raw_sections = [s.strip() for s in raw_sections if s.strip()]

        if not raw_sections:
            raise ValueError("No text could be extracted from this .txt file.")

        # If any section is very large, split it further by fixed char size
        sections: List[PageSection] = []
        for raw in raw_sections:
            if len(raw) <= _MAX_CHARS_PER_SECTION:
                sections.append(raw)
            else:
                for start in range(0, len(raw), _MAX_CHARS_PER_SECTION):
                    sections.append(raw[start : start + _MAX_CHARS_PER_SECTION])

        return [
            PageSection(
                text=s,
                page_or_sheet=f"Section {i + 1}",
                section_index=i,
            )
            for i, s in enumerate(sections)
        ]
