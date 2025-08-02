# init_db.py - Database initialization script
import sqlite3
import os
from werkzeug.security import generate_password_hash

def init_database():
    """Initialize the database with sample data"""
    db_path = 'users.db'
    
    # Remove existing database for fresh start
    if os.path.exists(db_path):
        os.remove(db_path)
    
    # Create database and tables
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create users table with proper schema
    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create index for email lookups
    cursor.execute('CREATE INDEX idx_users_email ON users(email)')
    cursor.execute('CREATE INDEX idx_users_name ON users(name)')
    
    # Insert sample users
    sample_users = [
        ('John Doe', 'john@example.com', 'password123'),
        ('Jane Smith', 'jane@example.com', 'securepass'),
        ('Bob Johnson', 'bob@example.com', 'mypassword'),
        ('Alice Brown', 'alice@example.com', 'testpass'),
        ('Charlie Wilson', 'charlie@example.com', 'demo123')
    ]
    
    for name, email, password in sample_users:
        password_hash = generate_password_hash(password)
        cursor.execute('''
            INSERT INTO users (name, email, password_hash)
            VALUES (?, ?, ?)
        ''', (name, email, password_hash))
    
    conn.commit()
    conn.close()
    
    print(f"Database initialized successfully at {db_path}")
    print("Sample users created:")
    for name, email, password in sample_users:
        print(f"  - {name} ({email}) - password: {password}")

if __name__ == '__main__':
    init_database()