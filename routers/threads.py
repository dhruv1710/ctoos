from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional, List
from pydantic import BaseModel
import uuid
from sqlalchemy import text

from models import get_db
from crud import threads as crud_threads

router = APIRouter(tags=["threads"])

class CreateThreadRequest(BaseModel):
    title: Optional[str] = None

class CreateMessageRequest(BaseModel):
    content: str
    is_sender_ai: bool = False
    sender_employee_id: Optional[str] = None

@router.get("/thread", response_model=List[Dict[str, Any]])
def get_all_threads(db: Session = Depends(get_db)):
    """Get all threads"""
    return crud_threads.get_all_threads(db=db)

@router.get("/thread/{thread_id}", response_model=Dict[str, Any])
def get_thread_messages(thread_id: str, db: Session = Depends(get_db)):
    """Get thread details and all messages"""
    # Get thread info
    thread = crud_threads.get_thread_by_id(db=db, thread_id=thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    
    # Get messages for this thread
    try:
        result = db.execute(text("SELECT * FROM chat_message WHERE thread_id = :thread_id ORDER BY created_on ASC"), {"thread_id": thread_id})
        messages = []
        for row in result:
            messages.append({
                "id": row.id,
                "content": row.content,
                "is_sender_ai": row.is_sender_ai,
                "sender_employee_id": row.sender_employee_id,
                "reaction_emoji": row.reaction_emoji,
                "viewed_once": row.viewed_once,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None
            })
    except Exception as e:
        messages = []
    
    return {
        "thread": thread,
        "messages": messages,
        "message_count": len(messages)
    }

@router.post("/thread/{thread_id}", response_model=Dict[str, Any])
def create_thread(
    thread_id: str,
    request: CreateThreadRequest,
    db: Session = Depends(get_db),
    created_by: str = Query(None, description="User creating the thread")
):
    """Create a new thread (if thread_id is 'new') or update existing thread"""
    if thread_id == "new":
        result = crud_threads.create_thread(
            db=db,
            title=request.title,
            created_by=created_by
        )
        
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["message"])
        
        return result
    else:
        # Update existing thread
        result = crud_threads.update_thread(
            db=db,
            thread_id=thread_id,
            updated_by=created_by
        )
        
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["message"])
        
        return result

@router.post("/thread/{thread_id}/chat", response_model=Dict[str, Any])
def add_message(
    thread_id: str,
    request: CreateMessageRequest,
    db: Session = Depends(get_db),
    created_by: str = Query(None, description="User creating the message")
):
    """Add a message to a thread"""
    # First check if thread exists
    thread = crud_threads.get_thread_by_id(db=db, thread_id=thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    
    # Create the message
    message_id = str(uuid.uuid4())
    
    try:
        insert_sql = """
        INSERT INTO chat_message (id, content, is_sender_ai, thread_id, sender_employee_id, created_by, updated_by)
        VALUES (:message_id, :content, :is_sender_ai, :thread_id, :sender_employee_id, :created_by, :updated_by)
        """
        
        db.execute(text(insert_sql), {
            "message_id": message_id,
            "content": request.content,
            "is_sender_ai": request.is_sender_ai,
            "thread_id": thread_id,
            "sender_employee_id": request.sender_employee_id,
            "created_by": created_by,
            "updated_by": created_by
        })
        
        # Update thread's updated_on timestamp
        crud_threads.update_thread(db=db, thread_id=thread_id, updated_by=created_by)
        
        db.commit()
        
        return {
            "success": True,
            "message_id": message_id,
            "thread_id": thread_id,
            "message": "Message added successfully"
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Failed to add message: {str(e)}")

@router.delete("/thread/{thread_id}", response_model=Dict[str, Any])
def delete_thread(thread_id: str, db: Session = Depends(get_db)):
    """Delete a thread and all its messages"""
    result = crud_threads.delete_thread(db=db, thread_id=thread_id)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result
