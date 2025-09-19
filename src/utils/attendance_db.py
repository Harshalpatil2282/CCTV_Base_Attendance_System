
# import sqlite3
# import os
# from datetime import datetime

# # Always resolve DB path relative to this file
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# DB_DIR = os.path.join(BASE_DIR, "..", "database")
# os.makedirs(DB_DIR, exist_ok=True)  # Ensure "database" folder exists

# DB_PATH = os.path.join(DB_DIR, "attendance.db")

# def init_db():
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()

#     # Create tables if not exists
#     cursor.execute('''CREATE TABLE IF NOT EXISTS students (
#                         student_id TEXT PRIMARY KEY,
#                         name TEXT NOT NULL)''')

#     cursor.execute('''CREATE TABLE IF NOT EXISTS attendance (
#                         id INTEGER PRIMARY KEY AUTOINCREMENT,
#                         student_id TEXT,
#                         name TEXT,
#                         time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
#                         FOREIGN KEY(student_id) REFERENCES students(student_id))''')

#     conn.commit()
#     conn.close()
#     return sqlite3.connect(DB_PATH)  # return open connection if needed

# def add_student(student_id, name):
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     cursor.execute("INSERT OR REPLACE INTO students (student_id, name) VALUES (?, ?)", (student_id, name))
#     conn.commit()
#     conn.close()

# def get_student_name(student_id):
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     cursor.execute("SELECT name FROM students WHERE student_id=?", (student_id,))
#     row = cursor.fetchone()
#     conn.close()
#     return row[0] if row else "Unknown"

# def mark_attendance(student_id):
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()

#     name = get_student_name(student_id)
#     cursor.execute("INSERT INTO attendance (student_id, name) VALUES (?, ?)", (student_id, name))

#     conn.commit()
#     conn.close()
#     return name

# def get_last_attendance_time(student_id):
#     """
#     Return the last attendance time as a datetime object for the given student_id,
#     or None if no attendance exists.
#     """
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     cursor.execute(
#         "SELECT time FROM attendance WHERE student_id=? ORDER BY time DESC LIMIT 1",
#         (student_id,)
#     )
#     row = cursor.fetchone()
#     conn.close()
#     if not row or not row[0]:
#         return None
#     ts = row[0]
#     # DB probably stores "YYYY-MM-DD HH:MM:SS" (CURRENT_TIMESTAMP). Parse robustly:
#     try:
#         return datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
#     except ValueError:
#         # fallback to ISO parse
#         return datetime.fromisoformat(ts)




# src/utils/attendance_db.py
import os
import sqlite3
from datetime import datetime, date

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DB_DIR = os.path.join(BASE, '..', 'database')
os.makedirs(DB_DIR, exist_ok=True)
DB_PATH = os.path.join(DB_DIR, 'attendance.db')

def get_conn():
    return sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES|sqlite3.PARSE_COLNAMES)

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS students (
            student_id TEXT PRIMARY KEY,
            name TEXT NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT,
            name TEXT,
            date TEXT,         -- YYYY-MM-DD
            time TEXT,         -- HH:MM:SS
            slot_name TEXT,
            slot_start TEXT,
            slot_end TEXT
        )
    ''')
    conn.commit()
    conn.close()

# Students
def add_student(student_id, name):
    conn = get_conn()
    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO students (student_id, name) VALUES (?, ?)', (str(student_id), name))
    conn.commit()
    conn.close()

def get_student_name(student_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute('SELECT name FROM students WHERE student_id=?', (str(student_id),))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

def get_all_students():
    conn = get_conn()
    c = conn.cursor()
    c.execute('SELECT student_id, name FROM students ORDER BY student_id')
    rows = c.fetchall()
    conn.close()
    return rows

def count_students():
    conn = get_conn()
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM students')
    n = c.fetchone()[0]
    conn.close()
    return n

# Attendance
def mark_attendance(student_id, slot_name=None, slot_start=None, slot_end=None):
    """Insert an attendance row. Returns True if inserted, False if duplicate for same day+slot."""
    student_id = str(student_id)
    name = get_student_name(student_id) or "Unknown"
    today = datetime.now().strftime("%Y-%m-%d")
    now_time = datetime.now().strftime("%H:%M:%S")

    conn = get_conn()
    c = conn.cursor()
    # if slot_name provided, ensure one mark per day per slot
    if slot_name:
        c.execute('''
            SELECT 1 FROM attendance
            WHERE student_id=? AND date=? AND slot_name=?
        ''', (student_id, today, slot_name))
        if c.fetchone():
            conn.close()
            return False

    # else if no slot provided, ensure one mark per day
    else:
        c.execute('''
            SELECT 1 FROM attendance
            WHERE student_id=? AND date=?
        ''', (student_id, today))
        if c.fetchone():
            conn.close()
            return False

    c.execute('''
        INSERT INTO attendance (student_id, name, date, time, slot_name, slot_start, slot_end)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (student_id, name, today, now_time, slot_name, slot_start, slot_end))
    conn.commit()
    conn.close()
    return True

def list_attendance_for_date(date_str):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''
        SELECT id, student_id, name, date, time, slot_name, slot_start, slot_end
        FROM attendance
        WHERE date=?
        ORDER BY time
    ''', (date_str,))
    rows = c.fetchall()
    conn.close()
    return rows

def edit_attendance_record(record_id, student_id, name, date_str, time_str, slot_name=None, slot_start=None, slot_end=None):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''
        UPDATE attendance
        SET student_id=?, name=?, date=?, time=?, slot_name=?, slot_start=?, slot_end=?
        WHERE id=?
    ''', (student_id, name, date_str, time_str, slot_name, slot_start, slot_end, record_id))
    conn.commit()
    conn.close()

def delete_attendance_record(record_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute('DELETE FROM attendance WHERE id=?', (record_id,))
    conn.commit()
    conn.close()

def count_present(date_str):
    conn = get_conn()
    c = conn.cursor()
    c.execute('SELECT COUNT(DISTINCT student_id) FROM attendance WHERE date=?', (date_str,))
    n = c.fetchone()[0]
    conn.close()
    return n
