import sqlite3
import datetime
from app.config import Config

def get_db_connection():
    conn = sqlite3.connect(Config.DB_PATH, check_same_thread=False, detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()

    # Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active INTEGER DEFAULT 1
        )
    ''')

    # Embeddings table (Each user can have multiple face samples)
    c.execute('''
        CREATE TABLE IF NOT EXISTS embeddings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            embedding BLOB NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')

    # Attendance Logs
    # status: 'IN', 'OUT', 'UNKNOWN'
    c.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            date DATE NOT NULL,
            status TEXT DEFAULT 'IN',
            confidence REAL,
            camera_id TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
        )
    ''')
    
    # Settings (Key-Value store for runtime config)
    c.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')

    conn.commit()
    conn.close()

def add_user(employee_id, name):
    conn = get_db_connection()
    c = conn.cursor()
    try:
        c.execute('INSERT INTO users (employee_id, name) VALUES (?, ?)', (employee_id, name))
        user_id = c.lastrowid
        conn.commit()
        return user_id
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def delete_user(user_id):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()

def log_attendance(user_id, status='IN', confidence=0.0):
    conn = get_db_connection()
    c = conn.cursor()
    now = datetime.datetime.now()
    today = now.date()
    
    c.execute('''
        INSERT INTO logs (user_id, timestamp, date, status, confidence, camera_id)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, now, today, status, confidence, Config.RTSP_URL))
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized.")
