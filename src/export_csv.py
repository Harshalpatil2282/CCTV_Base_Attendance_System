import sqlite3
import csv
from utils.attendance_db import DB_PATH

def export_to_csv(csv_file="attendance.csv"):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT student_id, name, time FROM attendance")
    rows = cursor.fetchall()
    conn.close()

    with open(csv_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Name", "Time"])
        writer.writerows(rows)

    print(f"✅ Attendance exported to {csv_file}")

if __name__ == "__main__":
    export_to_csv()
