import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from fastapi import UploadFile

from app.models.document import DocumentRecord


class FileStore:
    def __init__(self, upload_dir: str):
        self._upload_dir = Path(upload_dir)
        self._upload_dir.mkdir(parents=True, exist_ok=True)
        self._registry_path = self._upload_dir / "_registry.json"
        self._registry: Dict[str, dict] = self._load_registry()

    def _load_registry(self) -> dict:
        if self._registry_path.exists():
            with open(self._registry_path) as f:
                return json.load(f)
        return {}

    def _save_registry(self) -> None:
        with open(self._registry_path, "w") as f:
            json.dump(self._registry, f, indent=2, default=str)

    async def save_upload(self, file: UploadFile) -> Tuple[str, Path]:
        doc_id = str(uuid.uuid4())
        suffix = Path(file.filename).suffix.lower()
        dest = self._upload_dir / f"{doc_id}{suffix}"
        content = await file.read()
        dest.write_bytes(content)
        return doc_id, dest

    def register(self, doc_id: str, filename: str, file_type: str, chunk_count: int) -> None:
        self._registry[doc_id] = {
            "doc_id": doc_id,
            "filename": filename,
            "file_type": file_type,
            "chunk_count": chunk_count,
            "upload_time": datetime.utcnow().isoformat(),
        }
        self._save_registry()

    def get_upload_path(self, doc_id: str) -> Optional[Path]:
        suffix = self._registry.get(doc_id, {}).get("file_type", "")
        path = self._upload_dir / f"{doc_id}{suffix}"
        return path if path.exists() else None

    def list_documents(self) -> List[DocumentRecord]:
        return [DocumentRecord(**v) for v in self._registry.values()]

    def delete(self, doc_id: str) -> bool:
        record = self._registry.pop(doc_id, None)
        if record is None:
            return False
        suffix = record.get("file_type", "")
        path = self._upload_dir / f"{doc_id}{suffix}"
        if path.exists():
            path.unlink()
        self._save_registry()
        return True
