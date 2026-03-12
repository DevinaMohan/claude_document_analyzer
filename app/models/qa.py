from typing import List
from pydantic import BaseModel


class QuestionRequest(BaseModel):
    question: str
    doc_ids: List[str]


class AnswerResponse(BaseModel):
    answer: str
    sources: List[str]
