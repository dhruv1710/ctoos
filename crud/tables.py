from sqlalchemy import inspect, text
from sqlalchemy.orm import Session
from typing import List

def get_all_tables(db: Session) -> List[str]:
    """Get all table names from the database"""
    try:
        # Use raw SQL to query PostgreSQL system tables
        result = db.execute(text("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """))
        
        tables = [row[0] for row in result.fetchall()]
        print(f"Found tables: {tables}")
        return tables
        
    except Exception as e:
        print(f"Error getting tables: {e}")
        # Fallback to SQLAlchemy inspector
        try:
            inspector = inspect(db.bind)
            tables = inspector.get_table_names()
            print(f"Fallback - Found tables: {tables}")
            return tables
        except Exception as e2:
            print(f"Fallback also failed: {e2}")
            return []
