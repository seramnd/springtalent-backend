from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from fastapi import HTTPException

from app.core.dependencies import get_db
from app.core.security import get_current_user

from app.models.assessment_session import AssessmentSession

from app.models.question import Question
from app.models.answer import Answer

from app.schemas.assessment import SubmitAnswerRequest

from app.services.adaptive_engine import generate_assessment_questions

router = APIRouter()

@router.post("/start")
def start_assessment(
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    session = AssessmentSession(
        user_id=int(user_id)
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return {
        "session_id": session.id,
        "status": session.status
    }

@router.post("/answer")
def submit_answer(
    answer_data: SubmitAnswerRequest,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    question = (
        db.query(Question)
        .filter(
            Question.id == answer_data.question_id
        )
        .first()
    )

    if not question:
        raise HTTPException(
            status_code=404,
            detail="Question not found"
        )

    is_correct = (
        answer_data.selected_answer
        == question.correct_answer
    )

    answer = Answer(
        session_id=answer_data.session_id,
        question_id=answer_data.question_id,
        selected_answer=answer_data.selected_answer,
        is_correct=is_correct
    )

    db.add(answer)
    db.commit()

    return {
        "correct": is_correct
    }

@router.get("/generate")
def generate_questions(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user)
):

    domains = ["digita_design", "analog_design", "backend", "mixed_signal", "eda_tools", "verification"]

    questions = generate_assessment_questions(db)

    return {
        "total_questions": len(questions),
        "questions": [
            {
                "id": q.id,
                "question_text": q.question_text,
                "option_a": q.option_a,
                "option_b": q.option_b,
                "option_c": q.option_c,
                "option_d": q.option_d,
                "domain": q.domain,
                "difficulty": q.difficulty
            }
            for q in questions
        ]
    }
