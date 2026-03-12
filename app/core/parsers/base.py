from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import List


@dataclass
class PageSection:
    text: str
    page_or_sheet: str
    section_index: int


class BaseParser(ABC):
    @abstractmethod
    def parse(self, file_path: Path) -> List[PageSection]:
        pass
