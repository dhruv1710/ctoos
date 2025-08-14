from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Dict, Any, Optional, List
import uuid
from datetime import datetime

# QaModal CRUD functions
def create_qa_modal(
    db: Session,
    title: Optional[str] = None,
    subtitle: Optional[str] = None,
    created_by: str = None
) -> Dict[str, Any]:
    """Create a new QA modal"""
    modal_id = str(uuid.uuid4())
    
    try:
        insert_sql = """
        INSERT INTO qa_modal (id, title, subtitle, created_by, updated_by)
        VALUES (:modal_id, :title, :subtitle, :created_by, :updated_by)
        """
        
        db.execute(text(insert_sql), {
            "modal_id": modal_id,
            "title": title,
            "subtitle": subtitle,
            "created_by": created_by,
            "updated_by": created_by
        })
        db.commit()
        
        return {
            "success": True,
            "modal_id": modal_id,
            "message": "QA Modal created successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to create QA Modal"
        }

def get_all_qa_modals(db: Session) -> List[Dict[str, Any]]:
    """Get all QA modals"""
    try:
        result = db.execute(text("SELECT * FROM qa_modal ORDER BY created_on DESC"))
        modals = []
        for row in result:
            modals.append({
                "id": row.id,
                "title": row.title,
                "subtitle": row.subtitle,
                "primary_question_id": row.primary_question_id,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            })
        return modals
    except Exception as e:
        return []

def get_qa_modal_by_id(db: Session, modal_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific QA modal by ID"""
    try:
        result = db.execute(text("SELECT * FROM qa_modal WHERE id = :modal_id"), {"modal_id": modal_id})
        row = result.fetchone()
        
        if row:
            return {
                "id": row.id,
                "title": row.title,
                "subtitle": row.subtitle,
                "primary_question_id": row.primary_question_id,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            }
        return None
    except Exception as e:
        return None

def update_qa_modal(
    db: Session,
    modal_id: str,
    title: Optional[str] = None,
    subtitle: Optional[str] = None,
    primary_question_id: Optional[str] = None,
    updated_by: str = None
) -> Dict[str, Any]:
    """Update a QA modal"""
    try:
        update_sql = """
        UPDATE qa_modal 
        SET title = COALESCE(:title, title),
            subtitle = COALESCE(:subtitle, subtitle),
            primary_question_id = COALESCE(:primary_question_id, primary_question_id),
            updated_on = :updated_on,
            updated_by = :updated_by
        WHERE id = :modal_id
        """
        
        db.execute(text(update_sql), {
            "modal_id": modal_id,
            "title": title,
            "subtitle": subtitle,
            "primary_question_id": primary_question_id,
            "updated_on": datetime.utcnow(),
            "updated_by": updated_by
        })
        db.commit()
        
        return {
            "success": True,
            "message": "QA Modal updated successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to update QA Modal"
        }

def delete_qa_modal(db: Session, modal_id: str) -> Dict[str, Any]:
    """Delete a QA modal and all its questions"""
    try:
        # First delete all questions in the modal (cascade will handle answers and facts)
        delete_questions_sql = "DELETE FROM qa_question WHERE modal_id = :modal_id"
        db.execute(text(delete_questions_sql), {"modal_id": modal_id})
        
        # Then delete the modal
        delete_modal_sql = "DELETE FROM qa_modal WHERE id = :modal_id"
        db.execute(text(delete_modal_sql), {"modal_id": modal_id})
        
        db.commit()
        
        return {
            "success": True,
            "message": "QA Modal deleted successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to delete QA Modal"
        }

# QaQuestion CRUD functions
def create_qa_question(
    db: Session,
    modal_id: str,
    question: str,
    ai_instruction: Optional[str] = None,
    related_ref_id: Optional[str] = None,
    created_by: str = None
) -> Dict[str, Any]:
    """Create a new QA question"""
    question_id = str(uuid.uuid4())
    
    try:
        insert_sql = """
        INSERT INTO qa_question (id, modal_id, question, ai_instruction, related_ref_id, created_by, updated_by)
        VALUES (:question_id, :modal_id, :question, :ai_instruction, :related_ref_id, :created_by, :updated_by)
        """
        
        db.execute(text(insert_sql), {
            "question_id": question_id,
            "modal_id": modal_id,
            "question": question,
            "ai_instruction": ai_instruction,
            "related_ref_id": related_ref_id,
            "created_by": created_by,
            "updated_by": created_by
        })
        db.commit()
        
        return {
            "success": True,
            "question_id": question_id,
            "message": "QA Question created successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to create QA Question"
        }

def get_qa_questions_by_modal(db: Session, modal_id: str) -> List[Dict[str, Any]]:
    """Get all questions for a specific modal"""
    try:
        result = db.execute(text("SELECT * FROM qa_question WHERE modal_id = :modal_id ORDER BY created_on ASC"), {"modal_id": modal_id})
        questions = []
        for row in result:
            questions.append({
                "id": row.id,
                "modal_id": row.modal_id,
                "question": row.question,
                "ai_instruction": row.ai_instruction,
                "related_ref_id": row.related_ref_id,
                "latest_answer_id": row.latest_answer_id,
                "answer_updated_on": row.answer_updated_on.isoformat() if row.answer_updated_on else None,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            })
        return questions
    except Exception as e:
        return []

def get_qa_question_by_id(db: Session, question_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific QA question by ID"""
    try:
        result = db.execute(text("SELECT * FROM qa_question WHERE id = :question_id"), {"question_id": question_id})
        row = result.fetchone()
        
        if row:
            return {
                "id": row.id,
                "modal_id": row.modal_id,
                "question": row.question,
                "ai_instruction": row.ai_instruction,
                "related_ref_id": row.related_ref_id,
                "latest_answer_id": row.latest_answer_id,
                "answer_updated_on": row.answer_updated_on.isoformat() if row.answer_updated_on else None,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            }
        return None
    except Exception as e:
        return None

def update_qa_question(
    db: Session,
    question_id: str,
    question: Optional[str] = None,
    ai_instruction: Optional[str] = None,
    related_ref_id: Optional[str] = None,
    updated_by: str = None
) -> Dict[str, Any]:
    """Update a QA question"""
    try:
        update_sql = """
        UPDATE qa_question 
        SET question = COALESCE(:question, question),
            ai_instruction = COALESCE(:ai_instruction, ai_instruction),
            related_ref_id = COALESCE(:related_ref_id, related_ref_id),
            updated_on = :updated_on,
            updated_by = :updated_by
        WHERE id = :question_id
        """
        
        db.execute(text(update_sql), {
            "question_id": question_id,
            "question": question,
            "ai_instruction": ai_instruction,
            "related_ref_id": related_ref_id,
            "updated_on": datetime.utcnow(),
            "updated_by": updated_by
        })
        db.commit()
        
        return {
            "success": True,
            "message": "QA Question updated successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to update QA Question"
        }

def delete_qa_question(db: Session, question_id: str) -> Dict[str, Any]:
    """Delete a QA question and all its answers"""
    try:
        # First delete all answers for this question (cascade will handle facts)
        delete_answers_sql = "DELETE FROM qa_answer WHERE question_id = :question_id"
        db.execute(text(delete_answers_sql), {"question_id": question_id})
        
        # Then delete the question
        delete_question_sql = "DELETE FROM qa_question WHERE id = :question_id"
        db.execute(text(delete_question_sql), {"question_id": question_id})
        
        db.commit()
        
        return {
            "success": True,
            "message": "QA Question deleted successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to delete QA Question"
        }

# QaAnswer CRUD functions
def create_qa_answer(
    db: Session,
    question_id: str,
    response_text: Optional[str] = None,
    created_by: str = None
) -> Dict[str, Any]:
    """Create a new QA answer"""
    answer_id = str(uuid.uuid4())
    
    try:
        insert_sql = """
        INSERT INTO qa_answer (id, question_id, response_text, created_by, updated_by)
        VALUES (:answer_id, :question_id, :response_text, :created_by, :updated_by)
        """
        
        db.execute(text(insert_sql), {
            "answer_id": answer_id,
            "question_id": question_id,
            "response_text": response_text,
            "created_by": created_by,
            "updated_by": created_by
        })
        
        # Update the question's latest_answer_id and answer_updated_on
        update_question_sql = """
        UPDATE qa_question 
        SET latest_answer_id = :answer_id,
            answer_updated_on = :answer_updated_on,
            updated_on = :updated_on,
            updated_by = :updated_by
        WHERE id = :question_id
        """
        
        db.execute(text(update_question_sql), {
            "answer_id": answer_id,
            "question_id": question_id,
            "answer_updated_on": datetime.utcnow().date(),
            "updated_on": datetime.utcnow(),
            "updated_by": created_by
        })
        
        db.commit()
        
        return {
            "success": True,
            "answer_id": answer_id,
            "message": "QA Answer created successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to create QA Answer"
        }

def get_qa_answers_by_question(db: Session, question_id: str) -> List[Dict[str, Any]]:
    """Get all answers for a specific question"""
    try:
        result = db.execute(text("SELECT * FROM qa_answer WHERE question_id = :question_id ORDER BY created_on DESC"), {"question_id": question_id})
        answers = []
        for row in result:
            answers.append({
                "id": row.id,
                "question_id": row.question_id,
                "response_text": row.response_text,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            })
        return answers
    except Exception as e:
        return []

def get_qa_answer_by_id(db: Session, answer_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific QA answer by ID"""
    try:
        result = db.execute(text("SELECT * FROM qa_answer WHERE id = :answer_id"), {"answer_id": answer_id})
        row = result.fetchone()
        
        if row:
            return {
                "id": row.id,
                "question_id": row.question_id,
                "response_text": row.response_text,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            }
        return None
    except Exception as e:
        return None

def update_qa_answer(
    db: Session,
    answer_id: str,
    response_text: Optional[str] = None,
    updated_by: str = None
) -> Dict[str, Any]:
    """Update a QA answer"""
    try:
        update_sql = """
        UPDATE qa_answer 
        SET response_text = COALESCE(:response_text, response_text),
            updated_on = :updated_on,
            updated_by = :updated_by
        WHERE id = :answer_id
        """
        
        db.execute(text(update_sql), {
            "answer_id": answer_id,
            "response_text": response_text,
            "updated_on": datetime.utcnow(),
            "updated_by": updated_by
        })
        db.commit()
        
        return {
            "success": True,
            "message": "QA Answer updated successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to update QA Answer"
        }

def delete_qa_answer(db: Session, answer_id: str) -> Dict[str, Any]:
    """Delete a QA answer and all its facts"""
    try:
        # First delete all facts for this answer
        delete_facts_sql = "DELETE FROM fact WHERE answer_id = :answer_id"
        db.execute(text(delete_facts_sql), {"answer_id": answer_id})
        
        # Then delete the answer
        delete_answer_sql = "DELETE FROM qa_answer WHERE id = :answer_id"
        db.execute(text(delete_answer_sql), {"answer_id": answer_id})
        
        db.commit()
        
        return {
            "success": True,
            "message": "QA Answer deleted successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to delete QA Answer"
        }

# Fact CRUD functions
def create_fact(
    db: Session,
    answer_id: str,
    key: Optional[str] = None,
    value: Optional[str] = None,
    unit: Optional[str] = None,
    timeseries_data: Optional[str] = None,
    projection_logic: Optional[str] = None,
    created_by: str = None
) -> Dict[str, Any]:
    """Create a new fact"""
    fact_id = str(uuid.uuid4())
    
    try:
        insert_sql = """
        INSERT INTO fact (id, answer_id, key, value, unit, timeseries_data, projection_logic, created_by, updated_by)
        VALUES (:fact_id, :answer_id, :key, :value, :unit, :timeseries_data, :projection_logic, :created_by, :updated_by)
        """
        
        db.execute(text(insert_sql), {
            "fact_id": fact_id,
            "answer_id": answer_id,
            "key": key,
            "value": value,
            "unit": unit,
            "timeseries_data": timeseries_data,
            "projection_logic": projection_logic,
            "created_by": created_by,
            "updated_by": created_by
        })
        db.commit()
        
        return {
            "success": True,
            "fact_id": fact_id,
            "message": "Fact created successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to create fact"
        }

def get_facts_by_answer(db: Session, answer_id: str) -> List[Dict[str, Any]]:
    """Get all facts for a specific answer"""
    try:
        result = db.execute(text("SELECT * FROM fact WHERE answer_id = :answer_id ORDER BY created_on ASC"), {"answer_id": answer_id})
        facts = []
        for row in result:
            facts.append({
                "id": row.id,
                "answer_id": row.answer_id,
                "key": row.key,
                "value": row.value,
                "unit": row.unit,
                "timeseries_data": row.timeseries_data,
                "projection_logic": row.projection_logic,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            })
        return facts
    except Exception as e:
        return []

def get_fact_by_id(db: Session, fact_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific fact by ID"""
    try:
        result = db.execute(text("SELECT * FROM fact WHERE id = :fact_id"), {"fact_id": fact_id})
        row = result.fetchone()
        
        if row:
            return {
                "id": row.id,
                "answer_id": row.answer_id,
                "key": row.key,
                "value": row.value,
                "unit": row.unit,
                "timeseries_data": row.timeseries_data,
                "projection_logic": row.projection_logic,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            }
        return None
    except Exception as e:
        return None

def update_fact(
    db: Session,
    fact_id: str,
    key: Optional[str] = None,
    value: Optional[str] = None,
    unit: Optional[str] = None,
    timeseries_data: Optional[str] = None,
    projection_logic: Optional[str] = None,
    updated_by: str = None
) -> Dict[str, Any]:
    """Update a fact"""
    try:
        update_sql = """
        UPDATE fact 
        SET key = COALESCE(:key, key),
            value = COALESCE(:value, value),
            unit = COALESCE(:unit, unit),
            timeseries_data = COALESCE(:timeseries_data, timeseries_data),
            projection_logic = COALESCE(:projection_logic, projection_logic),
            updated_on = :updated_on,
            updated_by = :updated_by
        WHERE id = :fact_id
        """
        
        db.execute(text(update_sql), {
            "fact_id": fact_id,
            "key": key,
            "value": value,
            "unit": unit,
            "timeseries_data": timeseries_data,
            "projection_logic": projection_logic,
            "updated_on": datetime.utcnow(),
            "updated_by": updated_by
        })
        db.commit()
        
        return {
            "success": True,
            "message": "Fact updated successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to update fact"
        }

def delete_fact(db: Session, fact_id: str) -> Dict[str, Any]:
    """Delete a fact"""
    try:
        delete_fact_sql = "DELETE FROM fact WHERE id = :fact_id"
        db.execute(text(delete_fact_sql), {"fact_id": fact_id})
        db.commit()
        
        return {
            "success": True,
            "message": "Fact deleted successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to delete fact"
        }
