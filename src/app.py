# # app.py

# import os
# import cv2
# import torch
# import joblib
# import json
# import numpy as np
# import pandas as pd
# from datetime import datetime
# from facenet_pytorch import InceptionResnetV1, MTCNN
# from utils import attendance_db   # ✅ your DB utils

# # -------------------------
# # Setup
# # -------------------------
# BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# # ---- Load config ----
# config_path = os.path.join(BASE_DIR, "config.json")
# if os.path.exists(config_path):
#     with open(config_path, "r") as f:
#         config = json.load(f)
# else:
#     config = {"attendance_slots": []}

# SLOTS = config.get("attendance_slots", [])

# # ---- Directories ----
# MODEL_DIR = os.path.join(BASE_DIR, 'embeddings')
# ATTENDANCE_DIR = os.path.join(BASE_DIR, 'attendance_logs')
# os.makedirs(ATTENDANCE_DIR, exist_ok=True)

# device = 'cuda' if torch.cuda.is_available() else 'cpu'

# # ---- Load Models ----
# clf = joblib.load(os.path.join(MODEL_DIR, "classifier.pkl"))
# resnet = InceptionResnetV1(pretrained='vggface2').eval().to(device)
# mtcnn = MTCNN(image_size=160, margin=0, keep_all=False, device=device)

# # ---- Initialize DB ----
# attendance_db.init_db()


# # -------------------------
# # Helpers
# # -------------------------
# def get_current_slot(now):
#     """Find which slot the current time falls in (from config.json)."""
#     now_str = now.strftime("%H:%M")
#     for slot in SLOTS:
#         if slot["start"] <= now_str <= slot["end"]:
#             return slot
#     return None


# def get_csv_path():
#     """Return today’s CSV path."""
#     today = datetime.now().strftime("%Y-%m-%d")
#     return os.path.join(ATTENDANCE_DIR, f"attendance_{today}.csv")


# def mark_attendance(student_id):
#     """Mark attendance in DB + daily CSV, once per slot per student."""
#     name = attendance_db.get_student_name(student_id) or "Unknown"
#     now = datetime.now()
#     now_str = now.strftime("%H:%M:%S")
#     today_str = now.strftime("%Y-%m-%d")

#     # --- find active slot ---
#     slot = get_current_slot(now)
#     if not slot:
#         print(f"⚠️ No active slot for {now_str}, skipping {student_id} ({name})")
#         return

#     slot_name, slot_start, slot_end = slot["name"], slot["start"], slot["end"]

#     # --- load CSV ---
#     csv_path = get_csv_path()
#     if os.path.exists(csv_path):
#         df = pd.read_csv(csv_path)
#     else:
#         df = pd.DataFrame(columns=[
#             "Date", "Slot_Name", "Slot_Start", "Slot_End",
#             "ID", "Name", "Mark_Time"
#         ])

#     # --- check if already marked ---
#     already = (
#         (df["Date"] == today_str) &
#         (df["Slot_Name"] == slot_name) &
#         (df["ID"].astype(str) == str(student_id))
#     ).any()

#     if already:
#         print(f"📄 Already marked {student_id} ({name}) in {slot_name}")
#         return

#     # --- append new entry ---
#     new_entry = pd.DataFrame([[
#         today_str, slot_name, slot_start, slot_end, student_id, name, now_str
#     ]], columns=df.columns)

#     df = pd.concat([df, new_entry], ignore_index=True)
#     df.to_csv(csv_path, index=False)

#     print(f"✅ CSV marked {student_id} ({name}) in {slot_name} at {now_str}")

#     # --- update DB ---
#     # --- update DB ---
#     if attendance_db.mark_attendance(student_id):
#         print(f"✅ DB marked {student_id} ({name}) in {slot_name}")
#     else:
#         print(f"📄 DB already had {student_id} ({name}) in {slot_name}")



# # -------------------------
# # Recognition Loop
# # -------------------------
# def main():
#     cap = cv2.VideoCapture(0)
#     if not cap.isOpened():
#         print("❌ Camera not accessible")
#         return

#     print("🎥 Starting recognition... Press 'q' to quit.")

#     while True:
#         ret, frame = cap.read()
#         if not ret:
#             break

#         img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#         face = mtcnn(img)

#         if face is not None:
#             with torch.no_grad():
#                 emb = resnet(face.unsqueeze(0).to(device)).cpu().numpy()

#             pred = clf.predict(emb)[0]
#             proba = np.max(clf.predict_proba(emb))

#             if proba > 0.7:
#                 student_id = pred
#                 mark_attendance(student_id)
#                 label = f"{student_id}"
#             else:
#                 label = "Unknown"

#             cv2.putText(frame, label, (30, 30),
#                         cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

#         cv2.imshow("Attendance System", frame)

#         if cv2.waitKey(1) & 0xFF == ord("q"):
#             break

#     cap.release()
#     cv2.destroyAllWindows()
#     print("👋 Recognition stopped.")


# if __name__ == "__main__":
#     main()




import os
import json
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, send_file, flash,jsonify
from werkzeug.utils import secure_filename

from utils import attendance_db, train_utils
import recognize   # your recognition loop
import pandas as pd

# --------------------
# Setup
# --------------------
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATASET_DIR = os.path.join(BASE_DIR, "dataset")
LOGS_DIR = os.path.join(BASE_DIR, "attendance_logs")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

os.makedirs(DATASET_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = "supersecret"   # needed for flash messages

attendance_db.init_db()


# --------------------
# Routes
# --------------------
@app.route("/")
def index():
    num_students = attendance_db.count_students()
    recognition = {"running": False}   # default status
    return render_template("index.html", num_students=num_students, recognition=recognition)



# ---- Student Management ----
@app.route("/students")
def students_list():
    students = attendance_db.get_all_students()
    return render_template("students.html", students=students)


@app.route("/add_student", methods=["POST"])
def add_students():
    sid = request.form["student_id"].strip()
    name = request.form["name"].strip()
    photos = request.files.getlist("photos")

    if not sid or not name:
        flash("⚠️ Student ID and Name required")
        return redirect(url_for("students"))

    # save student to DB
    attendance_db.add_student(sid, name)

    # save photos
    student_dir = os.path.join(DATASET_DIR, sid)
    os.makedirs(student_dir, exist_ok=True)
    for photo in photos:
        if photo.filename:
            fname = secure_filename(photo.filename)
            photo.save(os.path.join(student_dir, fname))

    flash(f"✅ Student {sid} - {name} added")
    return redirect(url_for("students_list"))


@app.route("/delete_student/<sid>")
def delete_student(sid):
    attendance_db.delete_student(sid)
    # optionally delete dataset folder too
    flash(f"🗑️ Student {sid} deleted")
    return redirect(url_for("students"))


# ---- Slot Management ----
@app.route("/slots", methods=["GET", "POST"])
def slots_view():
    if request.method == "POST":
        name = request.form["slot_name"]
        start = request.form["slot_start"]
        end = request.form["slot_end"]

        config = load_config()
        config["attendance_slots"].append({
            "name": name, "start": start, "end": end
        })
        save_config(config)
        flash("✅ Slot added")
        return redirect(url_for("slots"))

    config = load_config()
    return render_template("slots.html", slots=config["attendance_slots"])


@app.route("/delete_slot/<slot_name>")
def delete_slot(slot_name):
    config = load_config()
    config["attendance_slots"] = [
        s for s in config["attendance_slots"] if s["name"] != slot_name
    ]
    save_config(config)
    flash(f"🗑️ Slot {slot_name} removed")
    return redirect(url_for("slots"))


# ---- Attendance ----
@app.route("/take_attendance")
def take_attendance():
    flash("🎥 Attendance started... Close window to stop")
    recognize.main()   # this runs recognition loop
    return redirect(url_for("index"))

@app.route('/stop_attendance', methods=['POST'])
def stop_attendance():
    # Example: stop video capture or attendance process
    global recognition
    recognition = False  
    return {"status": "stopped"}


@app.route("/attendance_logs")
def attendance_logs():
    logs = os.listdir(LOGS_DIR)
    logs = [f for f in logs if f.endswith(".csv")]
    return render_template("attendance_logs.html", logs=logs)


@app.route("/download_log/<fname>")
def download_log(fname):
    path = os.path.join(LOGS_DIR, fname)
    if os.path.exists(path):
        return send_file(path, as_attachment=True)
    flash("❌ File not found")
    return redirect(url_for("attendance_logs"))


# ---- Helpers ----
def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)
    return {"attendance_slots": []}


def save_config(cfg):
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f, indent=4)

@app.route('/trigger_train', methods=['POST'])
def trigger_train():
    try:
        # Call your training function here (e.g. utils.train_model())
        result = train_utils.train_model()   # <-- Replace with your training function
        return jsonify({"status": "success", "message": "Training completed", "result": result})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})


# --------------------
# Run
# --------------------
if __name__ == "__main__":
    app.run(debug=True)
