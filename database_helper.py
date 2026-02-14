import sqlite3
import json
from datetime import datetime
import hashlib
import secrets

DB_PATH = "bantay_kalusugan.db"

def hash_password(password):
    """Hash password with salt for secure storage. Returns None if password is invalid."""
    try:
        if not password or not isinstance(password, str):
            return None
        if len(password) < 6:
            return None
        salt = secrets.token_hex(16)
        pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return f"{salt}${pwd_hash.hex()}"
    except Exception as e:
        print(f"Error hashing password: {e}")
        return None

def verify_password(password, stored_hash):
    """Verify password against stored hash. Returns False if inputs are invalid."""
    try:
        if not password or not isinstance(password, str) or not stored_hash or not isinstance(stored_hash, str):
            return False
        if '$' not in stored_hash:
            return False
        salt, pwd_hash = stored_hash.split('$')
        new_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return new_hash.hex() == pwd_hash
    except Exception as e:
        print(f"Error verifying password: {e}")
        return False

def init_db():
    """Initialize database schema for users and assessments."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Users table (for fairness testing: age, sex, SES)
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_code TEXT UNIQUE,
        email TEXT UNIQUE,
        password_hash TEXT,
        age INTEGER,
        sex TEXT,
        ses TEXT,
        display_name TEXT,
        consent_given INTEGER DEFAULT 0,
        consent_date TEXT,
        created_at TEXT
    )''')
    
    # Assessments table (survey results + risk score)
    c.execute('''CREATE TABLE IF NOT EXISTS assessments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        bmi REAL,
        rice TEXT,
        sugar TEXT,
        smoke TEXT,
        family_history TEXT,
        cost_barrier TEXT,
        risk_score INTEGER,
        created_at TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')
    
    # Consent log table (track consent history)
    c.execute('''CREATE TABLE IF NOT EXISTS consent_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        language TEXT,
        consent_text_hash TEXT,
        consent_date TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')
    # Migration: ensure display_name column exists on older DBs
    c.execute("PRAGMA table_info(users)")
    cols = [r[1] for r in c.fetchall()]
    if 'display_name' not in cols:
        try:
            c.execute('ALTER TABLE users ADD COLUMN display_name TEXT')
        except Exception:
            pass
    
    conn.commit()
    conn.close()

def create_user(email, password, age, sex, ses, display_name=None):
    """Create a new user and return (user_id, user_code, user_email) or (None, None, None) on error.
    display_name is optional (string).
    """
    try:
        # Input validation
        if not email or not isinstance(email, str):
            print("Error: Email is required and must be a string")
            return None, None, None
        if not password or not isinstance(password, str):
            print("Error: Password is required and must be a string")
            return None, None, None
        if age is None or not isinstance(age, int) or age < 1 or age > 150:
            print("Error: Age must be a number between 1 and 150")
            return None, None, None
        if not sex or sex not in ["Male", "Female", "Other"]:
            print("Error: Sex must be selected")
            return None, None, None
        if not ses or ses not in ["Low", "Middle", "High"]:
            print("Error: Income must be selected")
            return None, None, None
        if display_name is not None and (not isinstance(display_name, str) or len(display_name.strip()) == 0):
            print("Error: display_name must be a non-empty string if provided")
            return None, None, None
        
        # Hash password
        pwd_hash = hash_password(password)
        if not pwd_hash:
            print("Error: Password hashing failed")
            return None, None, None
        
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        now = datetime.now().isoformat()
        
        # Check if email already exists
        c.execute('SELECT id FROM users WHERE email = ?', (email,))
        if c.fetchone() is not None:
            conn.close()
            print(f"Error: Email {email} already registered")
            return None, None, None
        
        # Generate unique user code for easy login (e.g., USR_00001)
        c.execute('SELECT COUNT(*) FROM users')
        count = c.fetchone()[0]
        user_code = f"USR_{str(count + 1).zfill(5)}"
        
        c.execute('''INSERT INTO users (user_code, email, password_hash, age, sex, ses, display_name, created_at)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''', 
                 (user_code, email.strip(), pwd_hash, age, sex, ses, display_name, now))
        conn.commit()
        user_id = c.lastrowid
        conn.close()
        return user_id, user_code, email.strip()
    except sqlite3.IntegrityError as e:
        print(f"Database integrity error: {e}")
        return None, None, None
    except Exception as e:
        print(f"Error creating user: {e}")
        return None, None, None

def get_user_by_email(email):
    """Retrieve user by email with password hash for login. Returns None if not found or error occurs."""
    try:
        if not email or not isinstance(email, str):
            return None
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT id, password_hash, age, sex, ses, display_name, consent_given FROM users WHERE email = ?', (email.strip(),))
        result = c.fetchone()
        conn.close()
        return result
    except Exception as e:
        print(f"Error retrieving user by email: {e}")
        return None

def get_user_by_code(user_code):
    """Retrieve user by user_code (backup login method)."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT id, age, sex, ses, consent_given FROM users WHERE user_code = ?', (user_code,))
    result = c.fetchone()
    conn.close()
    return result

def email_exists(email):
    """Check if email already exists. Returns False on error."""
    try:
        if not email or not isinstance(email, str):
            return False
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT id FROM users WHERE email = ?', (email.strip(),))
        result = c.fetchone()
        conn.close()
        return result is not None
    except Exception as e:
        print(f"Error checking if email exists: {e}")
        return False

def save_consent(user_id, language):
    """Save consent log for user. Returns True if successful, False otherwise."""
    try:
        if not user_id or not isinstance(user_id, int) or user_id < 1:
            print("Error: Valid user_id required")
            return False
        if not language or language not in ["en", "tl"]:
            print("Error: Valid language required")
            return False
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        now = datetime.now().isoformat()
        c.execute('''INSERT INTO consent_log (user_id, language, consent_date)
                     VALUES (?, ?, ?)''', (user_id, language, now))
        c.execute('''UPDATE users SET consent_given = 1, consent_date = ? WHERE id = ?''',
                  (now, user_id))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error saving consent: {e}")
        return False

def save_assessment(user_id, survey_data, risk_score):
    """Save assessment (survey results + calculated risk) to database. Returns True if successful."""
    try:
        if not user_id or not isinstance(user_id, int) or user_id < 1:
            print("Error: Valid user_id required")
            return False
        if not isinstance(survey_data, dict):
            print("Error: survey_data must be a dictionary")
            return False
        if risk_score is None or not isinstance(risk_score, (int, float)) or risk_score < 0 or risk_score > 100:
            print("Error: risk_score must be a number between 0 and 100")
            return False
        
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        now = datetime.now().isoformat()
        c.execute('''INSERT INTO assessments 
                     (user_id, bmi, rice, sugar, smoke, family_history, cost_barrier, risk_score, created_at)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (
                      user_id,
                      survey_data.get('bmi', 0),
                      survey_data.get('rice', ''),
                      survey_data.get('sugar', ''),
                      survey_data.get('smoke', ''),
                      json.dumps(survey_data.get('family_history', [])),
                      survey_data.get('cost_barrier', ''),
                      risk_score,
                      now
                  ))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error saving assessment: {e}")
        return False

def get_user_assessments(user_id):
    """Retrieve all assessments for a user (for dashboard history)."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT risk_score, created_at FROM assessments WHERE user_id = ? ORDER BY created_at DESC',
              (user_id,))
    assessments = c.fetchall()
    conn.close()
    return assessments

def get_latest_assessment(user_id):
    """Get the most recent assessment for a user."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT risk_score, created_at FROM assessments WHERE user_id = ? ORDER BY created_at DESC LIMIT 1',
              (user_id,))
    result = c.fetchone()
    conn.close()
    return result

# Initialize DB on import
init_db()
