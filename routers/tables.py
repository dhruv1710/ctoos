from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from models import get_db
from crud import tables as crud_tables

router = APIRouter(tags=["tables"])

@router.get("/tables", response_model=List[str])
def get_tables(db: Session = Depends(get_db)):
    """Get all tables in the database"""
    return crud_tables.get_all_tables(db=db)
