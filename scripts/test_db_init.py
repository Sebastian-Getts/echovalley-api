#!/usr/bin/env python3
"""
Test script to verify database initialization
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal, engine
from app.core.config import settings
from app.db.init_db import init_db
from sqlalchemy import text

def test_connection():
    """Test database connection"""
    print("Testing database connection...")
    print(f"Database URL: {settings.DATABASE_URL}")
    
    try:
        db = SessionLocal()
        result = db.execute(text("SELECT 1 as test"))
        row = result.fetchone()
        print(f"✓ Connection successful! Test query result: {row[0]}")
        db.close()
        return True
    except Exception as e:
        print(f"✗ Connection failed: {e}")
        print("\nPlease check:")
        print("1. MySQL service is running")
        print("2. Database 'echovalley' exists")
        print("3. Database credentials are correct")
        print(f"4. Current DATABASE_URL: {settings.DATABASE_URL}")
        return False

def test_init():
    """Test database initialization"""
    print("\nTesting database initialization...")
    
    try:
        db = SessionLocal()
        init_db(db)
        db.close()
        print("✓ Initialization completed!")
        return True
    except Exception as e:
        print(f"✗ Initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def verify_data():
    """Verify mock data was inserted"""
    print("\nVerifying mock data...")
    
    try:
        db = SessionLocal()
        
        # Check users
        result = db.execute(text("SELECT COUNT(*) FROM t_users"))
        user_count = result.scalar()
        print(f"  Users: {user_count}")
        
        # Check students
        result = db.execute(text("SELECT COUNT(*) FROM t_students"))
        student_count = result.scalar()
        print(f"  Students: {student_count}")
        
        # Check question types
        result = db.execute(text("SELECT COUNT(*) FROM t_question_types"))
        type_count = result.scalar()
        print(f"  Question types: {type_count}")
        
        # Check questions
        result = db.execute(text("SELECT COUNT(*) FROM t_questions"))
        question_count = result.scalar()
        print(f"  Questions: {question_count}")
        
        db.close()
        
        if user_count > 0 and student_count > 0 and type_count > 0 and question_count > 0:
            print("✓ Mock data verified!")
            return True
        else:
            print("✗ Some mock data is missing")
            return False
            
    except Exception as e:
        print(f"✗ Verification failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("Database Initialization Test")
    print("=" * 60)
    
    # Test connection
    if not test_connection():
        sys.exit(1)
    
    # Test initialization
    if not test_init():
        sys.exit(1)
    
    # Verify data
    if not verify_data():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("All tests passed! ✓")
    print("=" * 60)

