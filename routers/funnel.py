from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional, List
from pydantic import BaseModel

from models import get_db
from crud import funnel as crud_funnel

router = APIRouter(tags=["funnel"])

# Request models
class CreateFunnelRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    related_ref_id: Optional[str] = None
    top_count: Optional[int] = None
    bottom_count: Optional[int] = None
    total_steps: Optional[int] = None

class AddFunnelStepRequest(BaseModel):
    seq_no: int
    title: Optional[str] = None
    filter_query: Optional[str] = None
    item_count: Optional[int] = None
    progress_comment: Optional[str] = None
    view_id: Optional[str] = None

# Funnel endpoints
@router.get("/funnel", response_model=List[Dict[str, Any]])
def get_all_funnels(db: Session = Depends(get_db)):
    """Get all funnels"""
    return crud_funnel.get_all_funnels(db=db)

@router.post("/funnel", response_model=Dict[str, Any])
def create_funnel(
    request: CreateFunnelRequest,
    db: Session = Depends(get_db),
    created_by: str = Query(None, description="User creating the funnel")
):
    """Create a new funnel"""
    result = crud_funnel.create_funnel(
        db=db,
        title=request.title,
        description=request.description,
        related_ref_id=request.related_ref_id,
        top_count=request.top_count,
        bottom_count=request.bottom_count,
        total_steps=request.total_steps,
        created_by=created_by
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

@router.get("/funnel/{funnel_id}", response_model=Dict[str, Any])
def get_funnel_with_steps(funnel_id: str, db: Session = Depends(get_db)):
    """Get funnel details and all its steps"""
    # Get funnel info
    funnel = crud_funnel.get_funnel_by_id(db=db, funnel_id=funnel_id)
    if not funnel:
        raise HTTPException(status_code=404, detail="Funnel not found")
    
    # Get steps for this funnel
    steps = crud_funnel.get_funnel_steps(db=db, funnel_id=funnel_id)
    
    return {
        "funnel": funnel,
        "steps": steps,
        "step_count": len(steps)
    }

@router.delete("/funnel/{funnel_id}", response_model=Dict[str, Any])
def delete_funnel(funnel_id: str, db: Session = Depends(get_db)):
    """Delete a funnel and all its steps"""
    result = crud_funnel.delete_funnel(db=db, funnel_id=funnel_id)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

# FunnelStep endpoints (nested under funnel)
@router.get("/funnel/{funnel_id}/steps", response_model=List[Dict[str, Any]])
def get_funnel_steps(funnel_id: str, db: Session = Depends(get_db)):
    """Get all steps for a specific funnel"""
    # First check if funnel exists
    funnel = crud_funnel.get_funnel_by_id(db=db, funnel_id=funnel_id)
    if not funnel:
        raise HTTPException(status_code=404, detail="Funnel not found")
    
    return crud_funnel.get_funnel_steps(db=db, funnel_id=funnel_id)

@router.post("/funnel/{funnel_id}/steps", response_model=Dict[str, Any])
def add_funnel_step(
    funnel_id: str,
    request: AddFunnelStepRequest,
    db: Session = Depends(get_db),
    created_by: str = Query(None, description="User creating the step")
):
    """Add a new step to a funnel"""
    # First check if funnel exists
    funnel = crud_funnel.get_funnel_by_id(db=db, funnel_id=funnel_id)
    if not funnel:
        raise HTTPException(status_code=404, detail="Funnel not found")
    
    result = crud_funnel.add_funnel_step(
        db=db,
        funnel_id=funnel_id,
        seq_no=request.seq_no,
        title=request.title,
        filter_query=request.filter_query,
        item_count=request.item_count,
        progress_comment=request.progress_comment,
        view_id=request.view_id,
        created_by=created_by
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

@router.get("/funnel/{funnel_id}/steps/{step_id}", response_model=Dict[str, Any])
def get_funnel_step_by_id(funnel_id: str, step_id: str, db: Session = Depends(get_db)):
    """Get a specific step by ID (nested under funnel)"""
    # First check if funnel exists
    funnel = crud_funnel.get_funnel_by_id(db=db, funnel_id=funnel_id)
    if not funnel:
        raise HTTPException(status_code=404, detail="Funnel not found")
    
    # Get the step
    step = crud_funnel.get_funnel_step_by_id(db=db, step_id=step_id)
    if not step:
        raise HTTPException(status_code=404, detail="Funnel step not found")
    
    # Verify the step belongs to this funnel
    if step["funnel_id"] != funnel_id:
        raise HTTPException(status_code=400, detail="Step does not belong to this funnel")
    
    return {
        "funnel": funnel,
        "step": step
    }

@router.delete("/funnel/{funnel_id}/steps/{step_id}", response_model=Dict[str, Any])
def delete_funnel_step(
    funnel_id: str, 
    step_id: str, 
    db: Session = Depends(get_db),
    updated_by: str = Query(None, description="User deleting the step")
):
    """Delete a specific step (nested under funnel)"""
    # First check if funnel exists
    funnel = crud_funnel.get_funnel_by_id(db=db, funnel_id=funnel_id)
    if not funnel:
        raise HTTPException(status_code=404, detail="Funnel not found")
    
    # Get the step to verify it belongs to this funnel
    step = crud_funnel.get_funnel_step_by_id(db=db, step_id=step_id)
    if not step:
        raise HTTPException(status_code=404, detail="Funnel step not found")
    
    if step["funnel_id"] != funnel_id:
        raise HTTPException(status_code=400, detail="Step does not belong to this funnel")
    
    result = crud_funnel.delete_funnel_step(db=db, step_id=step_id, updated_by=updated_by)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result
