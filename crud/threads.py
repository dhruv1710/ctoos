from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Dict, Any, Optional, List
import uuid
from datetime import datetime

def create_thread(
    db: Session,
    title: Optional[str] = None,
    created_by: str = None
) -> Dict[str, Any]:
    """Create a new chat thread"""
    thread_id = str(uuid.uuid4())
    
    try:
        insert_sql = """
        INSERT INTO chat_thread (id, created_by, updated_by)
        VALUES (:thread_id, :created_by, :updated_by)
        """
        
        db.execute(text(insert_sql), {
            "thread_id": thread_id,
            "created_by": created_by,
            "updated_by": created_by
        })
        db.commit()
        
        return {
            "success": True,
            "thread_id": thread_id,
            "message": "Thread created successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to create thread"
        }

def get_all_threads(db: Session) -> List[Dict[str, Any]]:
    """Get all chat threads"""
    try:
        result = db.execute(text("SELECT * FROM chat_thread ORDER BY updated_on DESC"))
        threads = []
        for row in result:
            threads.append({
                "id": row.id,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            })
        return threads
    except Exception as e:
        return []

def get_thread_by_id(db: Session, thread_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific thread by ID"""
    try:
        result = db.execute(text("SELECT * FROM chat_thread WHERE id = :thread_id"), {"thread_id": thread_id})
        row = result.fetchone()
        
        if row:
            return {
                "id": row.id,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            }
        return None
    except Exception as e:
        return None

def update_thread(
    db: Session,
    thread_id: str,
    updated_by: str = None
) -> Dict[str, Any]:
    """Update thread's updated_on timestamp"""
    try:
        update_sql = """
        UPDATE chat_thread 
        SET updated_on = :updated_on, updated_by = :updated_by
        WHERE id = :thread_id
        """
        
        db.execute(text(update_sql), {
            "thread_id": thread_id,
            "updated_on": datetime.utcnow(),
            "updated_by": updated_by
        })
        db.commit()
        
        return {
            "success": True,
            "message": "Thread updated successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to update thread"
        }

def delete_thread(db: Session, thread_id: str) -> Dict[str, Any]:
    """Delete a chat thread and all its messages"""
    try:
        # First delete all messages in the thread
        delete_messages_sql = "DELETE FROM chat_message WHERE thread_id = :thread_id"
        db.execute(text(delete_messages_sql), {"thread_id": thread_id})
        
        # Then delete the thread
        delete_thread_sql = "DELETE FROM chat_thread WHERE id = :thread_id"
        db.execute(text(delete_thread_sql), {"thread_id": thread_id})
        
        db.commit()
        
        return {
            "success": True,
            "message": "Thread deleted successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to delete thread"
        }
