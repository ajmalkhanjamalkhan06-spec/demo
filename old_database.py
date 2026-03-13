import sqlite3
import os

DB_FILENAME = "smartscholar.db"

def get_connection():
    return sqlite3.connect(DB_FILENAME)

def init_db():
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT UNIQUE,
            mobile TEXT,
            auth_provider TEXT,
            state TEXT,
            course TEXT,
            cgpa REAL,
            income REAL,
            category TEXT,
            gender TEXT,
            whatsapp_notif INTEGER DEFAULT 0,
            email_notif INTEGER DEFAULT 1
        )
    ''')
    conn.commit()
    conn.close()

def create_user(name, email, mobile, auth_provider):
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute('''
            INSERT INTO users (name, email, mobile, auth_provider)
            VALUES (?, ?, ?, ?)
        ''', (name, email, mobile, auth_provider))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        # Email already exists
        return False
    finally:
        conn.close()

def get_user_by_email(email):
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE email = ?', (email,))
    user = c.fetchone()
    conn.close()
    return dict(user) if user else None

def update_user_profile(email, state, course, cgpa, income, category, gender):
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        UPDATE users 
        SET state=?, course=?, cgpa=?, income=?, category=?, gender=?
        WHERE email=?
    ''', (state, course, cgpa, income, category, gender, email))
    conn.commit()
    conn.close()

def update_user_settings(email, whatsapp, email_notif):
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        UPDATE users 
        SET whatsapp_notif=?, email_notif=?
        WHERE email=?
    ''', (whatsapp, email_notif, email))
    conn.commit()
    conn.close()
