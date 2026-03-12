import re
from pathlib import Path
from typing import List

from PyPDF2 import PdfReader

from .base import BaseParser, PageSection


class PdfParser(BaseParser):
    def parse(self, file_path: Path) -> List[PageSection]:
        reader = PdfReader(str(file_path))
        sections = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            text = re.sub(r"\n{3,}", "\n\n", text).strip()
            if text:
                sections.append(PageSection(
                    text=text,
                    page_or_sheet=f"Page {i + 1}",
                    section_index=i,
                ))
        if not sections:
            raise ValueError(
                "No text could be extracted from this PDF. "
                "It may be a scanned/image-based PDF."
            )
        return sections
