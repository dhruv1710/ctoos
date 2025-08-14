from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Dict, Any, Optional
import uuid
from datetime import datetime

def create_sql_view(
    db: Session, 
    view_name: str, 
    sql_query: str, 
    description: Optional[str] = None,
    created_by: str = None
) -> Dict[str, Any]:
    """Create a SQL view and store metadata in view master table"""
    
    # Generate unique view ID
    view_id = str(uuid.uuid4())
    
    # Create the SQL view
    create_view_sql = f"CREATE VIEW {view_name} AS {sql_query}"
    
    try:
        # Execute the CREATE VIEW statement
        db.execute(text(create_view_sql))
        db.commit()
        
        # Store metadata in view master table
        insert_metadata_sql = """
        INSERT INTO view (id, name, title, query, created_by, updated_by)
        VALUES (:view_id, :view_name, :title, :query, :created_by, :updated_by)
        """
        
        db.execute(text(insert_metadata_sql), {
            "view_id": view_id,
            "view_name": view_name,
            "title": description or view_name,
            "query": sql_query,
            "created_by": created_by,
            "updated_by": created_by
        })
        db.commit()
        
        return {
            "success": True,
            "view_id": view_id,
            "view_name": view_name,
            "message": f"View '{view_name}' created successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": f"Failed to create view '{view_name}'"
        }

def get_all_views(db: Session) -> list:
    """Get all views from the view master table"""
    try:
        result = db.execute(text("SELECT * FROM view ORDER BY created_on DESC"))
        views = []
        for row in result:
            views.append({
                "id": row.id,
                "name": row.name,
                "title": row.title,
                "query": row.query,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None
            })
        return views
    except Exception as e:
        return []

def get_view_by_id(db: Session, view_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific view by ID and execute its query to return data results"""
    try:
        # First get the view metadata
        result = db.execute(text("SELECT * FROM view WHERE id = :view_id"), {"view_id": view_id})
        row = result.fetchone()
        
        if not row:
            return None
        
        # Execute the view's SQL query to get the actual data
        data_result = db.execute(text(row.query))
        # Fix: Convert result rows to dictionaries properly
        columns = data_result.keys()
        data = [dict(zip(columns, row)) for row in data_result.fetchall()]
        
        return {
            "view_metadata": {
                "id": row.id,
                "name": row.name,
                "title": row.title,
                "query": row.query,
                "created_by": row.created_by,
                "created_on": row.created_on.isoformat() if row.created_on else None,
                "updated_on": row.updated_on.isoformat() if row.updated_on else None
            },
            "data": data,
            "row_count": len(data)
        }
    except Exception as e:
        return None

def delete_sql_view(db: Session, view_name: str) -> Dict[str, Any]:
    """Delete a SQL view and remove metadata"""
    try:
        # Drop the SQL view
        drop_view_sql = f"DROP VIEW IF EXISTS {view_name}"
        db.execute(text(drop_view_sql))
        
        # Remove metadata from view master table
        delete_metadata_sql = "DELETE FROM view WHERE name = :view_name"
        db.execute(text(delete_metadata_sql), {"view_name": view_name})
        
        db.commit()
        
        return {
            "success": True,
            "message": f"View '{view_name}' deleted successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e),
            "message": f"Failed to delete view '{view_name}'"
        }
