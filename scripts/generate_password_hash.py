#!/usr/bin/env python3
"""
Generate password hash for mock data
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import bcrypt
    
    def generate_hash(password: str) -> str:
        """Generate bcrypt hash for password"""
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    if __name__ == "__main__":
        if len(sys.argv) > 1:
            password = sys.argv[1]
        else:
            password = input("Enter password: ")
        
        hash_value = generate_hash(password)
        print(f"Password: {password}")
        print(f"Hash: {hash_value}")
        
except ImportError:
    print("Error: bcrypt module not found. Please install it: pip install bcrypt")
    sys.exit(1)

