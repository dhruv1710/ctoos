from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from pydantic import BaseModel

from models import get_db
from crud import views as crud_views

router = APIRouter(tags=["views"])

class CreateViewRequest(BaseModel):
    view_name: str
    sql_query: str
    description: Optional[str] = None

@router.post("/views", response_model=Dict[str, Any])
def create_view(
    request: CreateViewRequest,
    db: Session = Depends(get_db),
    created_by: str = Query(None, description="User creating the view")
):
    """Create a new SQL view"""
    result = crud_views.create_sql_view(
        db=db,
        view_name=request.view_name,
        sql_query=request.sql_query,
        description=request.description,
        created_by=created_by
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

@router.get("/views", response_model=list)
def get_views(db: Session = Depends(get_db)):
    """Get all views from the view master table"""
    return crud_views.get_all_views(db=db)

@router.get("/views/{view_id}", response_model=Dict[str, Any])
def get_view_by_id(view_id: str, db: Session = Depends(get_db)):
    """Get a specific view by ID"""
    view = crud_views.get_view_by_id(db=db, view_id=view_id)
    
    if not view:
        raise HTTPException(status_code=404, detail="View not found")
    
    return view

@router.delete("/views/{view_name}", response_model=Dict[str, Any])
def delete_view(view_name: str, db: Session = Depends(get_db)):
    """Delete a SQL view"""
    result = crud_views.delete_sql_view(db=db, view_name=view_name)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result
