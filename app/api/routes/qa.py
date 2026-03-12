from fastapi import APIRouter, Request, HTTPException

from app.models.qa import QuestionRequest, AnswerResponse

router = APIRouter(prefix="/qa", tags=["qa"])


@router.post("/ask", response_model=AnswerResponse)
def ask_question(body: QuestionRequest, request: Request):
    engine = request.app.state.qa_engine
    try:
        result = engine.answer(body.question, body.doc_ids)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return AnswerResponse(answer=result.answer, sources=result.sources)
