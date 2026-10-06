"""
Database initialization script
"""
import os
from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import Base, engine
from app.core.config import settings
from app.core.security import get_password_hash


def execute_sql_file(db: Session, file_path: Path, replace_passwords: bool = False):
    """Execute SQL file"""
    if not file_path.exists():
        print(f"Warning: SQL file not found: {file_path}")
        return
    
    # Verify database type before executing MySQL-specific SQL
    db_url_lower = settings.DATABASE_URL.lower()
    is_mysql = "mysql" in db_url_lower or "mariadb" in db_url_lower
    is_sqlite = "sqlite" in db_url_lower
    
    if is_sqlite:
        print("ERROR: SQLite detected! MySQL-specific SQL cannot be executed.")
        print(f"Current DATABASE_URL: {settings.safe_database_url}")
        raise ValueError("Cannot execute MySQL SQL on SQLite database")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    # Replace password placeholders with actual hashes if needed
    if replace_passwords:
        # User password (admin and Erin): 1004
        user_hash = get_password_hash("1004")
        # Student password: 1004
        student_hash = get_password_hash("1004")
        # Replace placeholders - match the exact format in SQL file
        # SQL format: '$2b$12$PLACEHOLDER_USER' or '$2b$12$PLACEHOLDER_STUDENT'
        sql_content = sql_content.replace("'$2b$12$PLACEHOLDER_USER'", f"'{user_hash}'")
        sql_content = sql_content.replace("'$2b$12$PLACEHOLDER_STUDENT'", f"'{student_hash}'")
        # Also handle without quotes (in case format differs)
        sql_content = sql_content.replace("$2b$12$PLACEHOLDER_USER", user_hash)
        sql_content = sql_content.replace("$2b$12$PLACEHOLDER_STUDENT", student_hash)
        # Backward compatibility: handle old PLACEHOLDER_ADMIN (should not be used anymore)
        sql_content = sql_content.replace("'$2b$12$PLACEHOLDER_ADMIN'", f"'{user_hash}'")
        sql_content = sql_content.replace("$2b$12$PLACEHOLDER_ADMIN", user_hash)
    
    # Handle SET statements separately (MySQL session commands)
    # These need to be executed before other statements
    set_statements = []
    other_statements = []
    
    # Better SQL parsing: handle multi-line statements properly
    # Process line by line, removing comments but preserving multi-line statements
    processed_lines = []
    in_statement = False
    
    for line in sql_content.split('\n'):
        stripped = line.strip()
        
        # Skip empty lines
        if not stripped:
            if in_statement:
                processed_lines.append('')  # Preserve blank lines within statements
            continue
        
        # Skip full-line comments (but not inline comments yet)
        if stripped.startswith('--'):
            continue
        
        # Remove inline comments (but preserve -- in strings)
        # Simple heuristic: if -- appears and we're not in a string, it's a comment
        if '--' in stripped:
            # Check if -- is inside quotes
            parts = stripped.split("'")
            if len(parts) > 1:
                # There are quotes, check each part
                result_parts = []
                for i, part in enumerate(parts):
                    if i % 2 == 0:
                        # Outside quotes
                        if '--' in part:
                            part = part[:part.index('--')]
                    result_parts.append(part)
                stripped = "'".join(result_parts).strip()
            else:
                # No quotes, safe to remove comment
                if '--' in stripped:
                    stripped = stripped[:stripped.index('--')].strip()
        
        if stripped:
            processed_lines.append(stripped)
            in_statement = True
    
    # Join all lines and split by semicolon
    content = ' '.join(processed_lines)
    
    # Split by semicolon
    raw_statements = [s.strip() for s in content.split(';') if s.strip()]
    
    # Categorize statements
    for stmt in raw_statements:
        stmt_upper = stmt.upper().strip()
        if not stmt_upper:
            continue
        
        # Handle SET statements
        if stmt_upper.startswith('SET '):
            set_statements.append(stmt)
        else:
            other_statements.append(stmt)
    
    # Execute SET statements first
    for stmt in set_statements:
        try:
            db.execute(text(stmt))
        except Exception as e:
            # SET statements might fail in some contexts, but that's usually OK
            print(f"Note: SET statement skipped: {stmt[:50]}...")
    
    # Execute other statements
    executed_count = 0
    error_count = 0
    inserted_rows = 0
    replaced_rows = 0
    deleted_rows = 0
    ignored_rows = 0
    
    for statement in other_statements:
        if statement:
            try:
                result = db.execute(text(statement))
                executed_count += 1
                
                # Get rowcount if available
                rowcount = None
                try:
                    if hasattr(result, 'rowcount') and result.rowcount is not None:
                        rowcount = result.rowcount
                except:
                    pass
                
                # Handle different statement types
                stmt_upper = statement.upper().strip()
                if stmt_upper.startswith("DELETE"):
                    if rowcount is not None and rowcount > 0:
                        deleted_rows += rowcount
                        print(f"  ✓ Deleted {rowcount} row(s)")
                    elif rowcount == 0:
                        print(f"  ℹ DELETE: No rows deleted (may not exist)")
                elif stmt_upper.startswith("REPLACE INTO"):
                    if rowcount is not None and rowcount > 0:
                        replaced_rows += rowcount
                        print(f"  ✓ Replaced/Inserted {rowcount} row(s) via REPLACE INTO")
                elif stmt_upper.startswith("INSERT"):
                    # For INSERT statements, check if rows were affected
                    if rowcount is not None and rowcount > 0:
                        inserted_rows += rowcount
                        print(f"  ✓ Inserted {rowcount} row(s)")
                    elif "IGNORE" in stmt_upper:
                        # INSERT IGNORE with 0 rows means duplicates were ignored
                        # Count approximate rows that would have been inserted
                        if "VALUES" in stmt_upper:
                            # Rough estimate: count VALUES clauses
                            values_count = stmt_upper.count("VALUES") + stmt_upper.count("),")
                            ignored_rows += max(1, values_count)
            except Exception as e:
                error_count += 1
                # Ignore errors for INSERT IGNORE statements (duplicate key errors)
                error_str = str(e)
                is_duplicate = "Duplicate entry" in error_str or "already exists" in error_str.lower()
                is_duplicate_index = "Duplicate key name" in error_str
                is_ignore_insert = "IGNORE" in statement.upper()
                
                if is_duplicate and is_ignore_insert:
                    # This is expected, silently continue
                    ignored_rows += 1
                elif "Table" in error_str and "already exists" in error_str.lower():
                    # Table already exists, this is OK
                    pass
                elif is_duplicate_index and statement.upper().startswith("CREATE INDEX"):
                    # Schema scripts are intentionally rerunnable.
                    pass
                else:
                    # Print unexpected errors
                    print(f"  ✗ Error executing SQL: {e}")
                    print(f"    Statement: {statement[:300]}...")
    
    print(f"  Executed {executed_count} statements, {error_count} errors")
    if deleted_rows > 0:
        print(f"  ✓ Deleted {deleted_rows} row(s)")
    if replaced_rows > 0:
        print(f"  ✓ Replaced/Inserted {replaced_rows} row(s) via REPLACE INTO")
    if inserted_rows > 0:
        print(f"  ✓ Successfully inserted {inserted_rows} new row(s)")
    if ignored_rows > 0 and "INSERT IGNORE" in ' '.join(other_statements).upper():
        print(f"  ℹ Skipped {ignored_rows} duplicate row(s) (INSERT IGNORE)")
    
    try:
        db.commit()
        print("  ✓ Changes committed successfully")
    except Exception as e:
        print(f"  ✗ Commit failed: {e}")
        db.rollback()
        raise


def init_db(db: Session, load_mock_data: bool = True):
    """
    Initialize database with schema and mock data

    Args:
        db: Database session
        load_mock_data: Whether to load mock data (default: True).
                       Set to False to only create tables without loading data.
    """
    try:
        # Get the project root directory
        project_root = Path(__file__).parent.parent.parent
        sql_schemas_dir = project_root / "sql" / "schemas"
        sql_mock_data_file = project_root / "sql" / "mock_data.sql"
        
        print(f"Project root: {project_root}")
        print(f"SQL schemas dir: {sql_schemas_dir}")
        print(f"Mock data file: {sql_mock_data_file}")
        
        # Verify database connection and type
        try:
            db.execute(text("SELECT 1"))
            print("Database connection verified.")
            
            # Detect database type
            db_type = "unknown"
            db_url_lower = settings.DATABASE_URL.lower()
            if "sqlite" in db_url_lower:
                db_type = "sqlite"
            elif "mysql" in db_url_lower or "mariadb" in db_url_lower:
                db_type = "mysql"
            elif "postgresql" in db_url_lower or "postgres" in db_url_lower:
                db_type = "postgresql"
            
            print(f"Database type detected: {db_type}")
            print(f"Database URL: {settings.safe_database_url}")
            
            # Verify it's MySQL (not SQLite)
            if db_type == "sqlite":
                print("=" * 60)
                print("ERROR: SQLite detected, but MySQL is required!")
                print("Please set database.url to MySQL in config.yaml")
                print(f"Current DATABASE_URL: {settings.safe_database_url}")
                print("=" * 60)
                raise ValueError("SQLite database detected, MySQL required for mock data")
            
            if db_type != "mysql":
                print(f"WARNING: Database type '{db_type}' may not support all SQL features")
                
        except Exception as e:
            print(f"ERROR: Cannot connect to database: {e}")
            print(f"Please check DATABASE_URL: {settings.safe_database_url}")
            raise
        
        # Create all tables using SQLAlchemy (for compatibility)
        print("Creating database tables...")
        Base.metadata.create_all(bind=engine)
        print("Tables created successfully.")
        
        # Execute schema SQL files in order
        schema_files = [
            "001_users.sql",
            "002_students.sql",
            "003_question_types.sql",
            "004_questions.sql",
            "009_student_answers.sql",
            "010_exam_papers.sql",
            "011_paper_questions.sql",
            "012_practice_sessions.sql",
        ]
        
        print("Executing schema SQL files...")
        for schema_file in schema_files:
            schema_path = sql_schemas_dir / schema_file
            if schema_path.exists():
                print(f"  Executing {schema_file}...")
                execute_sql_file(db, schema_path)
            else:
                print(f"  Warning: Schema file not found: {schema_file}")
        
        # Execute mock data SQL file (only if enabled via parameter)
        if not load_mock_data:
            print("=" * 60)
            print("Mock data initialization is SKIPPED")
            print(f"  Reason: startup_mode is 'start' (not 'init')")
            print("=" * 60)
            return

        # 兼容旧的配置方式：如果通过参数启用，还要检查配置文件
        if not settings.should_init_mock_data:
            print("=" * 60)
            print("Mock data initialization is DISABLED in config")
            print(f"  Environment: {settings.ENVIRONMENT}")
            print(f"  DEBUG: {settings.DEBUG}")
            print(f"  INIT_MOCK_DATA: {settings.INIT_MOCK_DATA}")
            print("=" * 60)
            return
        
        if sql_mock_data_file.exists():
            # Check if data already exists before inserting
            try:
                existing_user_count = db.execute(text("SELECT COUNT(*) FROM t_users")).scalar()
                existing_student_count = db.execute(text("SELECT COUNT(*) FROM t_students")).scalar()
                existing_type_count = db.execute(text("SELECT COUNT(*) FROM t_question_types")).scalar()
                existing_question_count = db.execute(text("SELECT COUNT(*) FROM t_questions")).scalar()
                
                print(f"Existing data - Users: {existing_user_count}, Students: {existing_student_count}, Types: {existing_type_count}, Questions: {existing_question_count}")
                
                # Only insert if tables are empty (or very few records)
                # This prevents duplicate inserts on every restart
                has_data = (existing_user_count > 0 or existing_student_count > 0 or 
                           existing_type_count > 0 or existing_question_count > 0)
                
                if has_data:
                    print("Mock data already exists. Executing SQL file anyway...")
                    print("Note: SQL file uses REPLACE INTO and DELETE to ensure data correctness.")
                    print("      Existing data will be replaced/updated as needed.")
                else:
                    print("No existing mock data found. Inserting mock data...")
            except Exception as e:
                print(f"Warning: Could not check existing data: {e}")
                print("Proceeding with mock data insertion...")
            
            print("Executing mock data SQL file...")
            print("Note: SQL file uses REPLACE INTO (replaces existing) and DELETE (cleans up) statements.")
            execute_sql_file(db, sql_mock_data_file, replace_passwords=True)
            print("Mock data initialization completed!")
            
            # Verify data after insertion
            try:
                user_count = db.execute(text("SELECT COUNT(*) FROM t_users")).scalar()
                student_count = db.execute(text("SELECT COUNT(*) FROM t_students")).scalar()
                type_count = db.execute(text("SELECT COUNT(*) FROM t_question_types")).scalar()
                question_count = db.execute(text("SELECT COUNT(*) FROM t_questions")).scalar()
                print(f"Final verification - Users: {user_count}, Students: {student_count}, Types: {type_count}, Questions: {question_count}")
            except Exception as e:
                print(f"Warning: Could not verify data: {e}")
        else:
            print(f"Warning: Mock data file not found: {sql_mock_data_file}")
            print(f"Expected path: {sql_mock_data_file.absolute()}")
    except Exception as e:
        print(f"ERROR during database initialization: {e}")
        import traceback
        traceback.print_exc()
        # Don't raise exception to allow app to start even if init fails
        # (useful for production where tables might already exist)
        print("Continuing startup despite initialization errors...")


if __name__ == "__main__":
    import argparse
    from app.core.database import SessionLocal

    parser = argparse.ArgumentParser(description="数据库初始化工具")
    parser.add_argument(
        "--no-mock",
        action="store_true",
        help="不加载 mock 数据，仅创建表结构"
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        load_mock = not args.no_mock
        print(f"初始化模式: {'仅创建表' if not load_mock else '创建表 + 加载 mock 数据'}")
        init_db(db, load_mock_data=load_mock)
    finally:
        db.close()
