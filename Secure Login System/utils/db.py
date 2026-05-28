import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    # Using parameterized queries inherently protects against SQL Injection,
    # but table creation is static here anyway.
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            totp_secret TEXT,
            is_2fa_enabled BOOLEAN DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def get_user_by_username(username):
    conn = get_db_connection()
    # Parameterized query to prevent SQL Injection
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return user

def create_user(username, password_hash):
    conn = get_db_connection()
    try:
        cursor = conn.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', (username, password_hash))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def enable_2fa(user_id, totp_secret):
    conn = get_db_connection()
    conn.execute('UPDATE users SET totp_secret = ?, is_2fa_enabled = 1 WHERE id = ?', (totp_secret, user_id))
    conn.commit()
    conn.close()
