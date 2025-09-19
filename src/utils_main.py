import os
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "attendance.db")


def init_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    c = conn.cursor()
    
    # students table stores minimal info
    c.execute('''
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT UNIQUE,
        name TEXT
    )
    ''')
    
    # attendance records
    c.execute('''
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT,
        name TEXT,
        ts TEXT
    )
    ''')
    
    conn.commit()
    return conn


def mark_attendance(student_id, name, conn=None):
    # marks attendance once per day per student
    if conn is None:
        conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    today = datetime.now().strftime('%Y-%m-%d')
    # check existing
    c.execute(
        'SELECT 1 FROM attendance WHERE student_id=? AND ts LIKE ?',
        (student_id, today + '%')
    )
    if c.fetchone():
        return False

    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    c.execute(
        'INSERT INTO attendance (student_id, name, ts) VALUES (?,?,?)',
        (student_id, name, ts)
    )
    conn.commit()
    return True


def list_attendance_for_date(date_str=None, conn=None):
    # date_str format YYYY-MM-DD, defaults to today
    if conn is None:
        conn = sqlite3.connect(DB_PATH)
    
    if date_str is None:
        date_str = datetime.now().strftime('%Y-%m-%d')
    
    c = conn.cursor()
    c.execute(
        'SELECT student_id, name, ts FROM attendance WHERE ts LIKE ? ORDER BY ts',
        (date_str + '%',)
    )
    return c.fetchall()
