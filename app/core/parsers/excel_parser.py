from pathlib import Path
from typing import List

import openpyxl

from .base import BaseParser, PageSection

ROWS_PER_CHUNK = 30
MAX_ROWS_PER_SHEET = 5000


class ExcelParser(BaseParser):
    def parse(self, file_path: Path) -> List[PageSection]:
        wb = openpyxl.load_workbook(str(file_path), read_only=True, data_only=True)
        sections = []
        section_index = 0

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                continue

            header = [str(c) if c is not None else "" for c in rows[0]]
            data_rows = rows[1: MAX_ROWS_PER_SHEET + 1]

            for batch_start in range(0, max(len(data_rows), 1), ROWS_PER_CHUNK):
                batch = data_rows[batch_start: batch_start + ROWS_PER_CHUNK]
                lines = [f"Sheet: {sheet_name}", f"Columns: {', '.join(header)}", ""]
                for row in batch:
                    cells = [str(c) if c is not None else "" for c in row]
                    lines.append(", ".join(cells))
                text = "\n".join(lines).strip()
                if text:
                    row_range = f"rows {batch_start + 2}–{batch_start + len(batch) + 1}"
                    sections.append(PageSection(
                        text=text,
                        page_or_sheet=f"Sheet '{sheet_name}' ({row_range})",
                        section_index=section_index,
                    ))
                    section_index += 1

        wb.close()
        if not sections:
            raise ValueError("No data found in this Excel file.")
        return sections
