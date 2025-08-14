from fastapi import FastAPI, Depends
from dotenv import load_dotenv
import os
from sqlalchemy.orm import Session
from sqlalchemy import text
from routers import tables, views, threads, multiqa, funnel
from models import get_db, Base, engine
from fastapi.middleware.cors import CORSMiddleware
# Load environment variables
load_dotenv()

# Create all database tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Database API")

app.add_middleware(
    CORSMiddleware, 
    allow_origins=["https://second-brain-platform.vercel.app/"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)
app.include_router(tables.router)
app.include_router(views.router)
app.include_router(threads.router)
app.include_router(multiqa.router)
app.include_router(funnel.router)

@app.get("/")
def root():
    return {"message": "Database API"}

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        # Test database connection
        db.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database": "error", "message": str(e)}

@app.get("/test-tables")
def test_tables(db: Session = Depends(get_db)):
    """Test endpoint to directly query tables"""
    try:
        # Test 1: Basic connection
        result = db.execute(text("SELECT 1 as test"))
        test_result = result.fetchone()
        
        # Test 2: Get all tables
        result = db.execute(text("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """))
        
        tables = [row[0] for row in result.fetchall()]
        
        # Test 3: Check if specific tables exist
        specific_tables = ['employee', 'task', 'product', 'sprint']
        existing_tables = []
        for table in specific_tables:
            result = db.execute(text(f"""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = '{table}'
                )
            """))
            exists = result.fetchone()[0]
            existing_tables.append({"table": table, "exists": exists})
        
        return {
            "connection_test": test_result[0] if test_result else None,
            "all_tables": tables,
            "table_count": len(tables),
            "specific_tables_check": existing_tables
        }
        
    except Exception as e:
        return {"error": str(e), "type": type(e).__name__}
