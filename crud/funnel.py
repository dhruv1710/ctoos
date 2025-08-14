from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Dict, Any, Optional, List
import uuid
from datetime import datetime

# Funnel CRUD functions
def create_funnel(
    db: Session,
    title: Optional[str] = None,
    description: Optional[str] = None,
    related_ref_id: Optional[str] = None,
    top_count: Optional[int] = None,
    bottom_count: Optional[int] = None,
    total_steps: Optional[int] = None,
    created_by: str = None
) -> Dict[str, Any]:
    """Create a new funnel"""
    funnel_id = str(uuid.uuid4())
    
    try:
        insert_sql = """
        INSERT INTO funnel (id, title, description, related_ref_id, top_count, bottom_count, total_steps, created_by, updated_by)
        VALUES (:funnel_id, :title, :description, :related_ref_id, :top_count, :bottom_count, :total_steps, :created_by, :updated_by)
        """
        
        db.execute(text(insert_sql), {
            "funnel_id": funnel_id,
            "title": title,
            "description": description,
            "related_ref_id": related_ref_id,
            "top_count": top_count,
            "bottom_count": bottom_count,
            "total_steps": total_steps,
            "created_by": created_by,
            "updated_by": created_by
        })
        db.commit()
        
        return {
            "success": True,
            "funnel_id": funnel_id,
            "message": "Funnel created successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to create funnel"
        }

def get_all_funnels(db: Session) -> List[Dict[str, Any]]:
    """Get all funnels"""
    try:
        result = db.execute(text("SELECT * FROM funnel ORDER BY created_on DESC"))
        funnels = []
        for row in result:
            funnels.append({
                "id": row.id,
                "title": row.title,
                "description": row.description,
                "related_ref_id": row.related_ref_id,
                "top_count": row.top_count,
                "bottom_count": row.bottom_count,
                "total_steps": row.total_steps,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            })
        return funnels
    except Exception as e:
        return []

def get_funnel_by_id(db: Session, funnel_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific funnel by ID"""
    try:
        result = db.execute(text("SELECT * FROM funnel WHERE id = :funnel_id"), {"funnel_id": funnel_id})
        row = result.fetchone()
        
        if row:
            return {
                "id": row.id,
                "title": row.title,
                "description": row.description,
                "related_ref_id": row.related_ref_id,
                "top_count": row.top_count,
                "bottom_count": row.bottom_count,
                "total_steps": row.total_steps,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            }
        return None
    except Exception as e:
        return None

def delete_funnel(db: Session, funnel_id: str) -> Dict[str, Any]:
    """Delete a funnel and all its steps"""
    try:
        # First delete all steps in the funnel (cascade will handle this automatically)
        delete_steps_sql = "DELETE FROM funnel_step WHERE funnel_id = :funnel_id"
        db.execute(text(delete_steps_sql), {"funnel_id": funnel_id})
        
        # Then delete the funnel
        delete_funnel_sql = "DELETE FROM funnel WHERE id = :funnel_id"
        db.execute(text(delete_funnel_sql), {"funnel_id": funnel_id})
        
        db.commit()
        
        return {
            "success": True,
            "message": "Funnel deleted successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to delete funnel"
        }

# FunnelStep CRUD functions
def add_funnel_step(
    db: Session,
    funnel_id: str,
    seq_no: int,
    title: Optional[str] = None,
    filter_query: Optional[str] = None,
    item_count: Optional[int] = None,
    progress_comment: Optional[str] = None,
    view_id: Optional[str] = None,
    created_by: str = None
) -> Dict[str, Any]:
    """Add a new step to a funnel"""
    step_id = str(uuid.uuid4())
    
    try:
        # Check if sequence number already exists for this funnel
        check_sql = "SELECT id FROM funnel_step WHERE funnel_id = :funnel_id AND seq_no = :seq_no"
        existing = db.execute(text(check_sql), {"funnel_id": funnel_id, "seq_no": seq_no}).fetchone()
        
        if existing:
            return {
                "success": False,
                "error": "Sequence number already exists",
                "message": "A step with this sequence number already exists in this funnel"
            }
        
        insert_sql = """
        INSERT INTO funnel_step (id, funnel_id, seq_no, title, filter_query, item_count, progress_comment, view_id, created_by, updated_by)
        VALUES (:step_id, :funnel_id, :seq_no, :title, :filter_query, :item_count, :progress_comment, :view_id, :created_by, :updated_by)
        """
        
        db.execute(text(insert_sql), {
            "step_id": step_id,
            "funnel_id": funnel_id,
            "seq_no": seq_no,
            "title": title,
            "filter_query": filter_query,
            "item_count": item_count,
            "progress_comment": progress_comment,
            "view_id": view_id,
            "created_by": created_by,
            "updated_by": created_by
        })
        
        # Update funnel's total_steps count
        update_funnel_sql = """
        UPDATE funnel 
        SET total_steps = (SELECT COUNT(*) FROM funnel_step WHERE funnel_id = :funnel_id),
            updated_on = :updated_on,
            updated_by = :updated_by
        WHERE id = :funnel_id
        """
        
        db.execute(text(update_funnel_sql), {
            "funnel_id": funnel_id,
            "updated_on": datetime.utcnow(),
            "updated_by": created_by
        })
        
        db.commit()
        
        return {
            "success": True,
            "step_id": step_id,
            "message": "Funnel step added successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to add funnel step"
        }

def get_funnel_steps(db: Session, funnel_id: str) -> List[Dict[str, Any]]:
    """Get all steps for a specific funnel"""
    try:
        result = db.execute(text("SELECT * FROM funnel_step WHERE funnel_id = :funnel_id ORDER BY seq_no ASC"), {"funnel_id": funnel_id})
        steps = []
        for row in result:
            steps.append({
                "id": row.id,
                "funnel_id": row.funnel_id,
                "seq_no": row.seq_no,
                "title": row.title,
                "filter_query": row.filter_query,
                "item_count": row.item_count,
                "progress_comment": row.progress_comment,
                "view_id": row.view_id,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            })
        return steps
    except Exception as e:
        return []

def get_funnel_step_by_id(db: Session, step_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific funnel step by ID"""
    try:
        result = db.execute(text("SELECT * FROM funnel_step WHERE id = :step_id"), {"step_id": step_id})
        row = result.fetchone()
        
        if row:
            return {
                "id": row.id,
                "funnel_id": row.funnel_id,
                "seq_no": row.seq_no,
                "title": row.title,
                "filter_query": row.filter_query,
                "item_count": row.item_count,
                "progress_comment": row.progress_comment,
                "view_id": row.view_id,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None,
                "updated_by": row.updated_by
            }
        return None
    except Exception as e:
        return None

def delete_funnel_step(db: Session, step_id: str, updated_by: str = None) -> Dict[str, Any]:
    """Delete a specific funnel step"""
    try:
        # First get the step to know which funnel it belongs to
        step = get_funnel_step_by_id(db=db, step_id=step_id)
        if not step:
            return {
                "success": False,
                "error": "Step not found",
                "message": "Funnel step not found"
            }
        
        funnel_id = step["funnel_id"]
        
        # Delete the step
        delete_step_sql = "DELETE FROM funnel_step WHERE id = :step_id"
        db.execute(text(delete_step_sql), {"step_id": step_id})
        
        # Update funnel's total_steps count
        update_funnel_sql = """
        UPDATE funnel 
        SET total_steps = (SELECT COUNT(*) FROM funnel_step WHERE funnel_id = :funnel_id),
            updated_on = :updated_on,
            updated_by = :updated_by
        WHERE id = :funnel_id
        """
        
        db.execute(text(update_funnel_sql), {
            "funnel_id": funnel_id,
            "updated_on": datetime.utcnow(),
            "updated_by": updated_by
        })
        
        db.commit()
        
        return {
            "success": True,
            "message": "Funnel step deleted successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to delete funnel step"
        }
