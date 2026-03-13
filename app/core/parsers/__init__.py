from .base import BaseParser, PageSection
from .pdf_parser import PdfParser
from .docx_parser import DocxParser
from .excel_parser import ExcelParser
from .txt_parser import TxtParser

_EXT_MAP = {
    ".pdf": PdfParser,
    ".docx": DocxParser,
    ".doc": DocxParser,
    ".xlsx": ExcelParser,
    ".xls": ExcelParser,
    ".txt": TxtParser,
}

SUPPORTED_EXTENSIONS = set(_EXT_MAP.keys())


def get_parser(filename: str) -> BaseParser:
    import os
    ext = os.path.splitext(filename)[-1].lower()
    cls = _EXT_MAP.get(ext)
    if cls is None:
        raise ValueError(
            f"Unsupported file type '{ext}'. "
            f"Supported: {', '.join(SUPPORTED_EXTENSIONS)}"
        )
    return cls()
