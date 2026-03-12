from pathlib import Path
from typing import List

from docx import Document
from docx.oxml.ns import qn

from .base import BaseParser, PageSection

PARAGRAPHS_PER_SECTION = 20


def _table_to_markdown(table) -> str:
    rows = []
    for i, row in enumerate(table.rows):
        cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
        rows.append("| " + " | ".join(cells) + " |")
        if i == 0:
            rows.append("|" + "|".join(["---"] * len(cells)) + "|")
    return "\n".join(rows)


def _para_text(para) -> str:
    style = para.style.name if para.style else ""
    text = para.text.strip()
    if not text:
        return ""
    if style.startswith("Heading 1"):
        return f"# {text}"
    if style.startswith("Heading 2"):
        return f"## {text}"
    if style.startswith("Heading 3"):
        return f"### {text}"
    return text


class DocxParser(BaseParser):
    def parse(self, file_path: Path) -> List[PageSection]:
        doc = Document(str(file_path))
        lines: List[str] = []

        # Iterate document body in order (paragraphs and tables)
        for child in doc.element.body:
            tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
            if tag == "p":
                from docx.text.paragraph import Paragraph
                para = Paragraph(child, doc)
                text = _para_text(para)
                if text:
                    lines.append(text)
            elif tag == "tbl":
                from docx.table import Table
                table = Table(child, doc)
                lines.append(_table_to_markdown(table))

        # Group lines into sections of PARAGRAPHS_PER_SECTION
        sections = []
        for i in range(0, max(len(lines), 1), PARAGRAPHS_PER_SECTION):
            batch = lines[i: i + PARAGRAPHS_PER_SECTION]
            text = "\n\n".join(batch).strip()
            if text:
                section_num = i // PARAGRAPHS_PER_SECTION + 1
                sections.append(PageSection(
                    text=text,
                    page_or_sheet=f"Section {section_num}",
                    section_index=section_num - 1,
                ))

        if not sections:
            raise ValueError("No text content found in this Word document.")
        return sections
