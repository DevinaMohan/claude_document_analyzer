from datetime import datetime
from pydantic import BaseModel


class DocumentRecord(BaseModel):
    doc_id: str
    filename: str
    file_type: str
    chunk_count: int
    upload_time: datetime


class UploadResponse(BaseModel):
    doc_id: str
    filename: str
    chunk_count: int
