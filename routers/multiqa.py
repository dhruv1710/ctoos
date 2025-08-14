from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional, List
from pydantic import BaseModel

from models import get_db
from crud import multiqa as crud_multiqa

router = APIRouter(tags=["multiqa"])

# Request models
class CreateQaModalRequest(BaseModel):
    title: Optional[str] = None
    subtitle: Optional[str] = None

class UpdateQaModalRequest(BaseModel):
    title: Optional[str] = None
    subtitle: Optional[str] = None
    primary_question_id: Optional[str] = None

class CreateQaQuestionRequest(BaseModel):
    question: str
    ai_instruction: Optional[str] = None
    related_ref_id: Optional[str] = None

class UpdateQaQuestionRequest(BaseModel):
    question: Optional[str] = None
    ai_instruction: Optional[str] = None
    related_ref_id: Optional[str] = None

class CreateQaAnswerRequest(BaseModel):
    response_text: Optional[str] = None

class UpdateQaAnswerRequest(BaseModel):
    response_text: Optional[str] = None

class CreateFactRequest(BaseModel):
    key: Optional[str] = None
    value: Optional[str] = None
    unit: Optional[str] = None
    timeseries_data: Optional[str] = None
    projection_logic: Optional[str] = None

class UpdateFactRequest(BaseModel):
    key: Optional[str] = None
    value: Optional[str] = None
    unit: Optional[str] = None
    timeseries_data: Optional[str] = None
    projection_logic: Optional[str] = None

# QaModal endpoints
@router.get("/multiqa", response_model=List[Dict[str, Any]])
def get_all_qa_modals(db: Session = Depends(get_db)):
    """Get all QA modals"""
    return crud_multiqa.get_all_qa_modals(db=db)

@router.post("/multiqa", response_model=Dict[str, Any])
def create_qa_modal(
    request: CreateQaModalRequest,
    db: Session = Depends(get_db),
    created_by: str = Query(None, description="User creating the modal")
):
    """Create a new QA modal"""
    result = crud_multiqa.create_qa_modal(
        db=db,
        title=request.title,
        subtitle=request.subtitle,
        created_by=created_by
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

@router.get("/multiqa/{modal_id}", response_model=Dict[str, Any])
def get_qa_modal_with_questions(modal_id: str, db: Session = Depends(get_db)):
    """Get QA modal details and all its questions"""
    # Get modal info
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    # Get questions for this modal
    questions = crud_multiqa.get_qa_questions_by_modal(db=db, modal_id=modal_id)
    
    return {
        "modal": modal,
        "questions": questions,
        "question_count": len(questions)
    }

@router.put("/multiqa/{modal_id}", response_model=Dict[str, Any])
def update_qa_modal(
    modal_id: str,
    request: UpdateQaModalRequest,
    db: Session = Depends(get_db),
    updated_by: str = Query(None, description="User updating the modal")
):
    """Update a QA modal"""
    result = crud_multiqa.update_qa_modal(
        db=db,
        modal_id=modal_id,
        title=request.title,
        subtitle=request.subtitle,
        primary_question_id=request.primary_question_id,
        updated_by=updated_by
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

@router.delete("/multiqa/{modal_id}", response_model=Dict[str, Any])
def delete_qa_modal(modal_id: str, db: Session = Depends(get_db)):
    """Delete a QA modal and all its questions"""
    result = crud_multiqa.delete_qa_modal(db=db, modal_id=modal_id)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

# QaQuestion endpoints (nested under modal)
@router.get("/multiqa/{modal_id}/questions", response_model=List[Dict[str, Any]])
def get_qa_questions_by_modal(modal_id: str, db: Session = Depends(get_db)):
    """Get all questions for a specific modal"""
    # First check if modal exists
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    return crud_multiqa.get_qa_questions_by_modal(db=db, modal_id=modal_id)

@router.post("/multiqa/{modal_id}/questions", response_model=Dict[str, Any])
def create_qa_question(
    modal_id: str,
    request: CreateQaQuestionRequest,
    db: Session = Depends(get_db),
    created_by: str = Query(None, description="User creating the question")
):
    """Create a new question in a modal"""
    # First check if modal exists
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    result = crud_multiqa.create_qa_question(
        db=db,
        modal_id=modal_id,
        question=request.question,
        ai_instruction=request.ai_instruction,
        related_ref_id=request.related_ref_id,
        created_by=created_by
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

# QaAnswer endpoints (nested under question)
@router.get("/multiqa/{modal_id}/{question_id}/answers", response_model=List[Dict[str, Any]])
def get_qa_answers_by_question(modal_id: str, question_id: str, db: Session = Depends(get_db)):
    """Get all answers for a specific question"""
    # First check if modal and question exist and belong together
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    return crud_multiqa.get_qa_answers_by_question(db=db, question_id=question_id)

@router.post("/multiqa/{modal_id}/{question_id}/answers", response_model=Dict[str, Any])
def create_qa_answer(
    modal_id: str,
    question_id: str,
    request: CreateQaAnswerRequest,
    db: Session = Depends(get_db),
    created_by: str = Query(None, description="User creating the answer")
):
    """Create a new answer for a question"""
    # First check if modal and question exist and belong together
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    result = crud_multiqa.create_qa_answer(
        db=db,
        question_id=question_id,
        response_text=request.response_text,
        created_by=created_by
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

# QaAnswer specific endpoints (nested under question)
@router.get("/multiqa/{modal_id}/{question_id}/answers/{answer_id}", response_model=Dict[str, Any])
def get_qa_answer_by_id(modal_id: str, question_id: str, answer_id: str, db: Session = Depends(get_db)):
    """Get a specific answer by ID (nested under question)"""
    # First check if modal, question, and answer exist and belong together
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    answer = crud_multiqa.get_qa_answer_by_id(db=db, answer_id=answer_id)
    if not answer:
        raise HTTPException(status_code=404, detail="QA Answer not found")
    
    if answer["question_id"] != question_id:
        raise HTTPException(status_code=400, detail="Answer does not belong to this question")
    
    return {
        "modal": modal,
        "question": question,
        "answer": answer
    }

@router.put("/multiqa/{modal_id}/{question_id}/answers/{answer_id}", response_model=Dict[str, Any])
def update_qa_answer(
    modal_id: str,
    question_id: str,
    answer_id: str,
    request: UpdateQaAnswerRequest,
    db: Session = Depends(get_db),
    updated_by: str = Query(None, description="User updating the answer")
):
    """Update a specific answer (nested under question)"""
    # First check if modal, question, and answer exist and belong together
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    answer = crud_multiqa.get_qa_answer_by_id(db=db, answer_id=answer_id)
    if not answer:
        raise HTTPException(status_code=404, detail="QA Answer not found")
    
    if answer["question_id"] != question_id:
        raise HTTPException(status_code=400, detail="Answer does not belong to this question")
    
    result = crud_multiqa.update_qa_answer(
        db=db,
        answer_id=answer_id,
        response_text=request.response_text,
        updated_by=updated_by
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

@router.delete("/multiqa/{modal_id}/{question_id}/answers/{answer_id}", response_model=Dict[str, Any])
def delete_qa_answer(modal_id: str, question_id: str, answer_id: str, db: Session = Depends(get_db)):
    """Delete a specific answer (nested under question)"""
    # First check if modal, question, and answer exist and belong together
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    answer = crud_multiqa.get_qa_answer_by_id(db=db, answer_id=answer_id)
    if not answer:
        raise HTTPException(status_code=404, detail="QA Answer not found")
    
    if answer["question_id"] != question_id:
        raise HTTPException(status_code=400, detail="Answer does not belong to this question")
    
    result = crud_multiqa.delete_qa_answer(db=db, answer_id=answer_id)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

# Fact endpoints (nested under answer) - MOVED BEFORE QUESTION ENDPOINTS TO AVOID ROUTE CONFLICT
@router.get("/multiqa/{modal_id}/{question_id}/answers/{answer_id}/facts", response_model=List[Dict[str, Any]])
def get_facts_by_answer(modal_id: str, question_id: str, answer_id: str, db: Session = Depends(get_db)):
    """Get all facts for a specific answer"""
    # First check if modal, question, and answer exist and belong together
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    answer = crud_multiqa.get_qa_answer_by_id(db=db, answer_id=answer_id)
    if not answer:
        raise HTTPException(status_code=404, detail="QA Answer not found")
    
    if answer["question_id"] != question_id:
        raise HTTPException(status_code=400, detail="Answer does not belong to this question")
    
    return crud_multiqa.get_facts_by_answer(db=db, answer_id=answer_id)

@router.post("/multiqa/{modal_id}/{question_id}/answers/{answer_id}/facts", response_model=Dict[str, Any])
def create_fact(
    modal_id: str,
    question_id: str,
    answer_id: str,
    request: CreateFactRequest,
    db: Session = Depends(get_db),
    created_by: str = Query(None, description="User creating the fact")
):
    """Create a new fact for an answer"""
    print(f"DEBUG: Creating fact for modal={modal_id}, question={question_id}, answer={answer_id}")
    
    # First check if modal, question, and answer exist and belong together
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        print(f"DEBUG: Modal not found: {modal_id}")
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        print(f"DEBUG: Question not found: {question_id}")
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        print(f"DEBUG: Question modal_id mismatch: {question['modal_id']} != {modal_id}")
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    answer = crud_multiqa.get_qa_answer_by_id(db=db, answer_id=answer_id)
    if not answer:
        print(f"DEBUG: Answer not found: {answer_id}")
        raise HTTPException(status_code=404, detail="QA Answer not found")
    
    if answer["question_id"] != question_id:
        print(f"DEBUG: Answer question_id mismatch: {answer['question_id']} != {question_id}")
        raise HTTPException(status_code=400, detail="Answer does not belong to this question")
    
    print(f"DEBUG: All validations passed, creating fact")
    
    result = crud_multiqa.create_fact(
        db=db,
        answer_id=answer_id,
        key=request.key,
        value=request.value,
        unit=request.unit,
        timeseries_data=request.timeseries_data,
        projection_logic=request.projection_logic,
        created_by=created_by
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

@router.get("/multiqa/{modal_id}/{question_id}/answers/{answer_id}/facts/{fact_id}", response_model=Dict[str, Any])
def get_fact_by_id(modal_id: str, question_id: str, answer_id: str, fact_id: str, db: Session = Depends(get_db)):
    """Get a specific fact by ID (nested under answer)"""
    # First check if modal, question, and answer exist and belong together
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    answer = crud_multiqa.get_qa_answer_by_id(db=db, answer_id=answer_id)
    if not answer:
        raise HTTPException(status_code=404, detail="QA Answer not found")
    
    if answer["question_id"] != question_id:
        raise HTTPException(status_code=400, detail="Answer does not belong to this question")
    
    # Get the fact
    fact = crud_multiqa.get_fact_by_id(db=db, fact_id=fact_id)
    if not fact:
        raise HTTPException(status_code=404, detail="Fact not found")
    
    # Verify the fact belongs to this answer
    if fact["answer_id"] != answer_id:
        raise HTTPException(status_code=400, detail="Fact does not belong to this answer")
    
    return {
        "modal": modal,
        "question": question,
        "answer": answer,
        "fact": fact
    }

@router.put("/multiqa/{modal_id}/{question_id}/answers/{answer_id}/facts/{fact_id}", response_model=Dict[str, Any])
def update_fact(
    modal_id: str,
    question_id: str,
    answer_id: str,
    fact_id: str,
    request: UpdateFactRequest,
    db: Session = Depends(get_db),
    updated_by: str = Query(None, description="User updating the fact")
):
    """Update a specific fact (nested under answer)"""
    # First check if modal, question, and answer exist and belong together
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    answer = crud_multiqa.get_qa_answer_by_id(db=db, answer_id=answer_id)
    if not answer:
        raise HTTPException(status_code=404, detail="QA Answer not found")
    
    if answer["question_id"] != question_id:
        raise HTTPException(status_code=400, detail="Answer does not belong to this question")
    
    # Get the fact to verify it belongs to this answer
    fact = crud_multiqa.get_fact_by_id(db=db, fact_id=fact_id)
    if not fact:
        raise HTTPException(status_code=404, detail="Fact not found")
    
    if fact["answer_id"] != answer_id:
        raise HTTPException(status_code=400, detail="Fact does not belong to this answer")
    
    result = crud_multiqa.update_fact(
        db=db,
        fact_id=fact_id,
        key=request.key,
        value=request.value,
        unit=request.unit,
        timeseries_data=request.timeseries_data,
        projection_logic=request.projection_logic,
        updated_by=updated_by
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

@router.delete("/multiqa/{modal_id}/{question_id}/answers/{answer_id}/facts/{fact_id}", response_model=Dict[str, Any])
def delete_fact(modal_id: str, question_id: str, answer_id: str, fact_id: str, db: Session = Depends(get_db)):
    """Delete a specific fact (nested under answer)"""
    # First check if modal, question, and answer exist and belong together
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    answer = crud_multiqa.get_qa_answer_by_id(db=db, answer_id=answer_id)
    if not answer:
        raise HTTPException(status_code=404, detail="QA Answer not found")
    
    if answer["question_id"] != question_id:
        raise HTTPException(status_code=400, detail="Answer does not belong to this question")
    
    # Get the fact to verify it belongs to this answer
    fact = crud_multiqa.get_fact_by_id(db=db, fact_id=fact_id)
    if not fact:
        raise HTTPException(status_code=404, detail="Fact not found")
    
    if fact["answer_id"] != answer_id:
        raise HTTPException(status_code=400, detail="Fact does not belong to this answer")
    
    result = crud_multiqa.delete_fact(db=db, fact_id=fact_id)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

# QaQuestion specific endpoints (nested under modal) - MOVED AFTER FACTS ENDPOINTS
@router.get("/multiqa/{modal_id}/{question_id}", response_model=Dict[str, Any])
def get_qa_question_by_id(modal_id: str, question_id: str, db: Session = Depends(get_db)):
    """Get a specific question by ID (nested under modal)"""
    # First check if modal exists
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    # Get the question
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    # Verify the question belongs to this modal
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    return {
        "modal": modal,
        "question": question
    }

@router.put("/multiqa/{modal_id}/{question_id}", response_model=Dict[str, Any])
def update_qa_question(
    modal_id: str,
    question_id: str,
    request: UpdateQaQuestionRequest,
    db: Session = Depends(get_db),
    updated_by: str = Query(None, description="User updating the question")
):
    """Update a specific question (nested under modal)"""
    # First check if modal exists
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    # Get the question to verify it belongs to this modal
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    result = crud_multiqa.update_qa_question(
        db=db,
        question_id=question_id,
        question=request.question,
        ai_instruction=request.ai_instruction,
        related_ref_id=request.related_ref_id,
        updated_by=updated_by
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

@router.delete("/multiqa/{modal_id}/{question_id}", response_model=Dict[str, Any])
def delete_qa_question(modal_id: str, question_id: str, db: Session = Depends(get_db)):
    """Delete a specific question (nested under modal)"""
    # First check if modal exists
    modal = crud_multiqa.get_qa_modal_by_id(db=db, modal_id=modal_id)
    if not modal:
        raise HTTPException(status_code=404, detail="QA Modal not found")
    
    # Get the question to verify it belongs to this modal
    question = crud_multiqa.get_qa_question_by_id(db=db, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="QA Question not found")
    
    if question["modal_id"] != modal_id:
        raise HTTPException(status_code=400, detail="Question does not belong to this modal")
    
    result = crud_multiqa.delete_qa_question(db=db, question_id=question_id)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result
