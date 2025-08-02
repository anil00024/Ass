# app.py - Main Flask Application
from flask import Flask, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.exceptions import BadRequest
import sqlite3
import os
import logging
from functools import wraps
import secrets
import re
from datetime import datetime, timedelta
import jwt

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['DATABASE'] = 'users.db'

# Database Management Class
class DatabaseManager:
    def __init__(self, db_path):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """Initialize database with proper schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            conn.commit()
    
    def get_connection(self):
        """Get database connection with row factory"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

# User Service Class
class UserService:
    def __init__(self, db_manager):
        self.db_manager = db_manager
    
    def validate_email(self, email):
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def validate_user_data(self, data, update=False):
        """Validate user input data"""
        errors = []
        
        if not update and 'name' not in data:
            errors.append("Name is required")
        elif 'name' in data and not data['name'].strip():
            errors.append("Name cannot be empty")
        
        if not update and 'email' not in data:
            errors.append("Email is required")
        elif 'email' in data:
            if not self.validate_email(data['email']):
                errors.append("Invalid email format")
        
        if not update and 'password' not in data:
            errors.append("Password is required")
        elif 'password' in data:
            if len(data['password']) < 6:
                errors.append("Password must be at least 6 characters long")
        
        return errors
    
    def create_user(self, user_data):
        """Create a new user with validation"""
        errors = self.validate_user_data(user_data)
        if errors:
            raise ValueError("; ".join(errors))
        
        try:
            with self.db_manager.get_connection() as conn:
                # Check if email already exists
                existing = conn.execute(
                    "SELECT id FROM users WHERE email = ?", 
                    (user_data['email'],)
                ).fetchone()
                
                if existing:
                    raise ValueError("Email already exists")
                
                password_hash = generate_password_hash(user_data['password'])
                
                cursor = conn.execute('''
                    INSERT INTO users (name, email, password_hash)
                    VALUES (?, ?, ?)
                ''', (user_data['name'], user_data['email'], password_hash))
                
                user_id = cursor.lastrowid
                conn.commit()
                
                return self.get_user_by_id(user_id)
        
        except sqlite3.IntegrityError as e:
            logger.error(f"Database integrity error: {e}")
            raise ValueError("Email already exists")
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            raise
    
    def get_all_users(self):
        """Get all users (without passwords)"""
        try:
            with self.db_manager.get_connection() as conn:
                users = conn.execute(
                    "SELECT id, name, email, created_at FROM users ORDER BY name"
                ).fetchall()
                return [dict(user) for user in users]
        except Exception as e:
            logger.error(f"Error fetching users: {e}")
            raise
    
    def get_user_by_id(self, user_id):
        """Get user by ID (without password)"""
        try:
            with self.db_manager.get_connection() as conn:
                user = conn.execute(
                    "SELECT id, name, email, created_at FROM users WHERE id = ?",
                    (user_id,)
                ).fetchone()
                return dict(user) if user else None
        except Exception as e:
            logger.error(f"Error fetching user {user_id}: {e}")
            raise
    
    def update_user(self, user_id, user_data):
        """Update user with validation"""
        if not user_data:
            raise ValueError("No data provided for update")
        
        errors = self.validate_user_data(user_data, update=True)
        if errors:
            raise ValueError("; ".join(errors))
        
        try:
            with self.db_manager.get_connection() as conn:
                # Check if user exists
                existing = conn.execute(
                    "SELECT id FROM users WHERE id = ?", (user_id,)
                ).fetchone()
                
                if not existing:
                    return None
                
                # Build update query dynamically
                fields = []
                values = []
                
                if 'name' in user_data:
                    fields.append("name = ?")
                    values.append(user_data['name'])
                
                if 'email' in user_data:
                    # Check email uniqueness
                    email_check = conn.execute(
                        "SELECT id FROM users WHERE email = ? AND id != ?",
                        (user_data['email'], user_id)
                    ).fetchone()
                    
                    if email_check:
                        raise ValueError("Email already exists")
                    
                    fields.append("email = ?")
                    values.append(user_data['email'])
                
                if 'password' in user_data:
                    fields.append("password_hash = ?")
                    values.append(generate_password_hash(user_data['password']))
                
                if fields:
                    fields.append("updated_at = CURRENT_TIMESTAMP")
                    values.append(user_id)
                    
                    query = f"UPDATE users SET {', '.join(fields)} WHERE id = ?"
                    conn.execute(query, values)
                    conn.commit()
                
                return self.get_user_by_id(user_id)
        
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"Error updating user {user_id}: {e}")
            raise
    
    def delete_user(self, user_id):
        """Delete user by ID"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error deleting user {user_id}: {e}")
            raise
    
    def search_users_by_name(self, name):
        """Search users by name"""
        try:
            with self.db_manager.get_connection() as conn:
                users = conn.execute(
                    "SELECT id, name, email, created_at FROM users WHERE name LIKE ? ORDER BY name",
                    (f"%{name}%",)
                ).fetchall()
                return [dict(user) for user in users]
        except Exception as e:
            logger.error(f"Error searching users: {e}")
            raise
    
    def authenticate_user(self, email, password):
        """Authenticate user for login"""
        try:
            with self.db_manager.get_connection() as conn:
                user = conn.execute(
                    "SELECT id, name, email, password_hash FROM users WHERE email = ?",
                    (email,)
                ).fetchone()
                
                if user and check_password_hash(user['password_hash'], password):
                    return {'id': user['id'], 'name': user['name'], 'email': user['email']}
                return None
        except Exception as e:
            logger.error(f"Error authenticating user: {e}")
            raise

# Initialize services
db_manager = DatabaseManager(app.config['DATABASE'])
user_service = UserService(db_manager)

# Error Handlers
@app.errorhandler(400)
def bad_request(error):
    return jsonify({'error': 'Bad request', 'message': str(error)}), 400

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

# Helper function for JSON validation
def validate_json():
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if request.method in ['POST', 'PUT'] and not request.is_json:
                return jsonify({'error': 'Content-Type must be application/json'}), 400
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Routes
@app.route('/', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'message': 'User Management API is running',
        'timestamp': datetime.utcnow().isoformat()
    })

@app.route('/users', methods=['GET'])
def get_users():
    """Get all users"""
    try:
        users = user_service.get_all_users()
        return jsonify({
            'users': users,
            'count': len(users)
        })
    except Exception as e:
        logger.error(f"Error in get_users: {e}")
        return jsonify({'error': 'Failed to fetch users'}), 500

@app.route('/user/<int:user_id>', methods=['GET'])
def get_user(user_id):
    """Get specific user"""
    try:
        user = user_service.get_user_by_id(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        return jsonify(user)
    except Exception as e:
        logger.error(f"Error in get_user: {e}")
        return jsonify({'error': 'Failed to fetch user'}), 500

@app.route('/users', methods=['POST'])
@validate_json()
def create_user():
    """Create new user"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        user = user_service.create_user(data)
        return jsonify({
            'message': 'User created successfully',
            'user': user
        }), 201
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error in create_user: {e}")
        return jsonify({'error': 'Failed to create user'}), 500

@app.route('/user/<int:user_id>', methods=['PUT'])
@validate_json()
def update_user(user_id):
    """Update user"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        user = user_service.update_user(user_id, data)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'message': 'User updated successfully',
            'user': user
        })
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error in update_user: {e}")
        return jsonify({'error': 'Failed to update user'}), 500

@app.route('/user/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    """Delete user"""
    try:
        success = user_service.delete_user(user_id)
        if not success:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({'message': 'User deleted successfully'})
    
    except Exception as e:
        logger.error(f"Error in delete_user: {e}")
        return jsonify({'error': 'Failed to delete user'}), 500

@app.route('/search', methods=['GET'])
def search_users():
    """Search users by name"""
    try:
        name = request.args.get('name')
        if not name:
            return jsonify({'error': 'Name parameter is required'}), 400
        
        users = user_service.search_users_by_name(name)
        return jsonify({
            'users': users,
            'count': len(users),
            'query': name
        })
    
    except Exception as e:
        logger.error(f"Error in search_users: {e}")
        return jsonify({'error': 'Failed to search users'}), 500

@app.route('/login', methods=['POST'])
@validate_json()
def login():
    """User login endpoint"""
    try:
        data = request.get_json()
        if not data or 'email' not in data or 'password' not in data:
            return jsonify({'error': 'Email and password required'}), 400
        
        user = user_service.authenticate_user(data['email'], data['password'])
        if not user:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Generate JWT token (simplified for demo)
        token = jwt.encode({
            'user_id': user['id'],
            'email': user['email'],
            'exp': datetime.utcnow() + timedelta(hours=24)
        }, app.config['SECRET_KEY'], algorithm='HS256')
        
        return jsonify({
            'message': 'Login successful',
            'user': user,
            'token': token
        })
    
    except Exception as e:
        logger.error(f"Error in login: {e}")
        return jsonify({'error': 'Login failed'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)