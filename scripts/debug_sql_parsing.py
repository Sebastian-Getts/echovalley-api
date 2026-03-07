#!/usr/bin/env python3
"""
Debug script to test SQL parsing logic
"""
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.init_db import execute_sql_file
from app.core.database import SessionLocal
from app.core.security import get_password_hash

def test_sql_parsing():
    """Test SQL parsing with mock_data.sql"""
    project_root = Path(__file__).parent.parent
    sql_mock_data_file = project_root / "sql" / "mock_data.sql"
    
    if not sql_mock_data_file.exists():
        print(f"Error: Mock data file not found: {sql_mock_data_file}")
        return False
    
    print("Reading SQL file...")
    with open(sql_mock_data_file, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    print(f"File size: {len(sql_content)} characters")
    print(f"Number of lines: {len(sql_content.split(chr(10)))}")
    
    # Test password replacement
    print("\nTesting password replacement...")
    admin_hash = get_password_hash("admin123")
    student_hash = get_password_hash("1004")
    
    print(f"Admin hash: {admin_hash[:30]}...")
    print(f"Student hash: {student_hash[:30]}...")
    
    # Check if placeholders exist
    admin_placeholder_count = sql_content.count("PLACEHOLDER_ADMIN")
    student_placeholder_count = sql_content.count("PLACEHOLDER_STUDENT")
    
    print(f"\nFound {admin_placeholder_count} admin placeholders")
    print(f"Found {student_placeholder_count} student placeholders")
    
    # Replace placeholders
    sql_content = sql_content.replace("'$2b$12$PLACEHOLDER_ADMIN'", f"'{admin_hash}'")
    sql_content = sql_content.replace("'$2b$12$PLACEHOLDER_STUDENT'", f"'{student_hash}'")
    sql_content = sql_content.replace("$2b$12$PLACEHOLDER_ADMIN", admin_hash)
    sql_content = sql_content.replace("$2b$12$PLACEHOLDER_STUDENT", student_hash)
    
    remaining_admin = sql_content.count("PLACEHOLDER_ADMIN")
    remaining_student = sql_content.count("PLACEHOLDER_STUDENT")
    
    print(f"Remaining admin placeholders: {remaining_admin}")
    print(f"Remaining student placeholders: {remaining_student}")
    
    if remaining_admin > 0 or remaining_student > 0:
        print("WARNING: Some placeholders were not replaced!")
        return False
    
    # Test SQL statement parsing
    print("\nTesting SQL statement parsing...")
    
    # Process lines
    processed_lines = []
    for line in sql_content.split('\n'):
        stripped = line.strip()
        if not stripped or stripped.startswith('--'):
            continue
        
        # Remove inline comments
        if '--' in stripped:
            parts = stripped.split("'")
            if len(parts) > 1:
                result_parts = []
                for i, part in enumerate(parts):
                    if i % 2 == 0:
                        if '--' in part:
                            part = part[:part.index('--')]
                    result_parts.append(part)
                stripped = "'".join(result_parts).strip()
            else:
                if '--' in stripped:
                    stripped = stripped[:stripped.index('--')].strip()
        
        if stripped:
            processed_lines.append(stripped)
    
    content = ' '.join(processed_lines)
    statements = [s.strip() for s in content.split(';') if s.strip()]
    
    print(f"Parsed {len(statements)} SQL statements")
    
    # Count INSERT statements
    insert_count = sum(1 for s in statements if s.upper().startswith('INSERT'))
    print(f"Found {insert_count} INSERT statements")
    
    # Show first few statements
    print("\nFirst 3 statements:")
    for i, stmt in enumerate(statements[:3], 1):
        print(f"{i}. {stmt[:100]}...")
    
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("SQL Parsing Debug Test")
    print("=" * 60)
    
    if test_sql_parsing():
        print("\n✓ SQL parsing test passed!")
    else:
        print("\n✗ SQL parsing test failed!")
        sys.exit(1)

