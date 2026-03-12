import io
import zipfile
from pathlib import Path

import pytest

from app.core.parsers import get_parser, SUPPORTED_EXTENSIONS
from app.core.parsers.base import PageSection


# ---------------------------------------------------------------------------
# Helpers to build minimal valid files in memory
# ---------------------------------------------------------------------------

def _make_pdf(tmp_path: Path, text: str = "Hello from PDF page one.") -> Path:
    """Create a minimal single-page PDF using only stdlib (no reportlab)."""
    content = f"""%PDF-1.4
1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]
  /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj
4 0 obj << /Length {len(text) + 50} >>
stream
BT /F1 12 Tf 72 720 Td ({text}) Tj ET
endstream
endobj
5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj
xref
0 6
0000000000 65535 f
trailer << /Size 6 /Root 1 0 R >>
startxref
9
%%EOF"""
    path = tmp_path / "test.pdf"
    path.write_text(content)
    return path


def _make_docx(tmp_path: Path, text: str = "Hello from Word document.") -> Path:
    """Create a minimal valid .docx file (ZIP-based OOXML)."""
    path = tmp_path / "test.docx"
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml"'
        ' ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '</Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"'
        ' Target="word/document.xml"/>'
        '</Relationships>'
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body>'
        f'<w:p><w:r><w:t>{text}</w:t></w:r></w:p>'
        '</w:body>'
        '</w:document>'
    )
    word_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)
        zf.writestr("word/_rels/document.xml.rels", word_rels)
    path.write_bytes(buf.getvalue())
    return path


def _make_xlsx(tmp_path: Path) -> Path:
    """Create a minimal .xlsx using openpyxl."""
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws.append(["Name", "Age", "City"])
    ws.append(["Alice", 30, "New York"])
    ws.append(["Bob", 25, "London"])
    path = tmp_path / "test.xlsx"
    wb.save(str(path))
    return path


# ---------------------------------------------------------------------------
# get_parser / extension dispatch
# ---------------------------------------------------------------------------

class TestGetParser:
    def test_supported_extensions_not_empty(self):
        assert len(SUPPORTED_EXTENSIONS) > 0

    def test_pdf_extension(self):
        parser = get_parser("report.pdf")
        from app.core.parsers.pdf_parser import PdfParser
        assert isinstance(parser, PdfParser)

    def test_docx_extension(self):
        parser = get_parser("notes.docx")
        from app.core.parsers.docx_parser import DocxParser
        assert isinstance(parser, DocxParser)

    def test_xlsx_extension(self):
        parser = get_parser("data.xlsx")
        from app.core.parsers.excel_parser import ExcelParser
        assert isinstance(parser, ExcelParser)

    def test_xls_extension(self):
        parser = get_parser("data.xls")
        from app.core.parsers.excel_parser import ExcelParser
        assert isinstance(parser, ExcelParser)

    def test_unsupported_extension_raises(self):
        with pytest.raises(ValueError, match="Unsupported"):
            get_parser("image.png")

    def test_case_insensitive_extension(self):
        parser = get_parser("REPORT.PDF")
        from app.core.parsers.pdf_parser import PdfParser
        assert isinstance(parser, PdfParser)


# ---------------------------------------------------------------------------
# DOCX parser
# ---------------------------------------------------------------------------

class TestDocxParser:
    def test_returns_page_sections(self, tmp_path):
        path = _make_docx(tmp_path)
        parser = get_parser("test.docx")
        sections = parser.parse(path)
        assert isinstance(sections, list)
        assert len(sections) >= 1
        assert all(isinstance(s, PageSection) for s in sections)

    def test_text_is_non_empty(self, tmp_path):
        path = _make_docx(tmp_path, text="Sample text for testing.")
        parser = get_parser("test.docx")
        sections = parser.parse(path)
        combined = " ".join(s.text for s in sections)
        assert "Sample text for testing." in combined

    def test_section_index_starts_at_zero(self, tmp_path):
        path = _make_docx(tmp_path)
        parser = get_parser("test.docx")
        sections = parser.parse(path)
        assert sections[0].section_index == 0

    def test_page_or_sheet_label(self, tmp_path):
        path = _make_docx(tmp_path)
        parser = get_parser("test.docx")
        sections = parser.parse(path)
        assert all("Section" in s.page_or_sheet for s in sections)


# ---------------------------------------------------------------------------
# Excel parser
# ---------------------------------------------------------------------------

class TestExcelParser:
    def test_returns_page_sections(self, tmp_path):
        path = _make_xlsx(tmp_path)
        parser = get_parser("test.xlsx")
        sections = parser.parse(path)
        assert isinstance(sections, list)
        assert len(sections) >= 1
        assert all(isinstance(s, PageSection) for s in sections)

    def test_contains_column_headers(self, tmp_path):
        path = _make_xlsx(tmp_path)
        parser = get_parser("test.xlsx")
        sections = parser.parse(path)
        # Every chunk should repeat the header
        for s in sections:
            assert "Name" in s.text
            assert "Age" in s.text

    def test_contains_data(self, tmp_path):
        path = _make_xlsx(tmp_path)
        parser = get_parser("test.xlsx")
        sections = parser.parse(path)
        combined = " ".join(s.text for s in sections)
        assert "Alice" in combined
        assert "Bob" in combined

    def test_sheet_name_in_source(self, tmp_path):
        path = _make_xlsx(tmp_path)
        parser = get_parser("test.xlsx")
        sections = parser.parse(path)
        assert all("Sheet1" in s.page_or_sheet for s in sections)

    def test_empty_workbook_raises(self, tmp_path):
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        # Leave completely empty
        path = tmp_path / "empty.xlsx"
        wb.save(str(path))
        parser = get_parser("empty.xlsx")
        with pytest.raises(ValueError, match="No data"):
            parser.parse(path)
