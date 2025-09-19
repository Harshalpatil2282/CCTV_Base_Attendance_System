import os
import cv2
import torch
import joblib
import json
import numpy as np
import pandas as pd
from datetime import datetime
from facenet_pytorch import InceptionResnetV1, MTCNN
from utils import attendance_db   # ✅ your DB utils

# --------------------
# Setup
# --------------------
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# ---- Load config ----
config_path = os.path.join(BASE_DIR, "config.json")
if os.path.exists(config_path):
    with open(config_path, "r") as f:
        config = json.load(f)
else:
    config = {"attendance_slots": []}

SLOTS = config.get("attendance_slots", [])

# ---- Directories ----
MODEL_DIR = os.path.join(BASE_DIR, "embeddings")
ATTENDANCE_DIR = os.path.join(BASE_DIR, "attendance_logs")
os.makedirs(ATTENDANCE_DIR, exist_ok=True)

device = "cuda" if torch.cuda.is_available() else "cpu"

# ---- Load Models ----
clf = joblib.load(os.path.join(MODEL_DIR, "classifier.pkl"))
resnet = InceptionResnetV1(pretrained="vggface2").eval().to(device)
mtcnn = MTCNN(image_size=160, margin=0, keep_all=False, device=device)

# ---- Initialize DB ----
attendance_db.init_db()

# --------------------
# Helpers
# --------------------
def get_csv_path():
    today = datetime.now().strftime("%Y-%m-%d")
    return os.path.join(ATTENDANCE_DIR, f"attendance_{today}.csv")


def get_current_slot(now):
    now_str = now.strftime("%H:%M")
    for slot in SLOTS:
        if slot["start"] <= now_str <= slot["end"]:
            return slot
    return None


def mark_attendance(student_id):
    """Mark attendance in DB + daily CSV, once per slot per student."""
    name = attendance_db.get_student_name(student_id) or "Unknown"
    now = datetime.now()
    now_str = now.strftime("%H:%M:%S")
    today_str = now.strftime("%Y-%m-%d")

    slot = get_current_slot(now)
    if not slot:
        print(f"⚠️ No active slot for {now_str}, skipping {student_id} ({name})")
        return

    slot_name, slot_start, slot_end = slot["name"], slot["start"], slot["end"]

    csv_path = get_csv_path()
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
    else:
        df = pd.DataFrame(columns=[
            "Date", "Slot_Name", "Slot_Start", "Slot_End",
            "ID", "Name", "Mark_Time"
        ])

    already = (
        (df["Date"] == today_str) &
        (df["Slot_Name"] == slot_name) &
        (df["ID"].astype(str) == str(student_id))
    ).any()

    if already:
        print(f"📄 Already marked {student_id} ({name}) in {slot_name}")
        return

    new_entry = pd.DataFrame([[
        today_str, slot_name, slot_start, slot_end,
        student_id, name, now_str
    ]], columns=df.columns)

    df = pd.concat([df, new_entry], ignore_index=True)
    df.to_csv(csv_path, index=False)

    print(f"✅ CSV marked {student_id} ({name}) in {slot_name} at {now_str}")
    attendance_db.mark_attendance(student_id)

# --------------------
# Recognition Loop
# --------------------
def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Camera not accessible")
        return

    print("🎥 Starting recognition... Press 'q' to quit.")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        face = mtcnn(img)

        if face is not None:
            with torch.no_grad():
                emb = resnet(face.unsqueeze(0).to(device)).cpu().numpy()

            pred = clf.predict(emb)[0]
            proba = np.max(clf.predict_proba(emb))

            if proba > 0.7:
                student_id = pred
                mark_attendance(student_id)
                label = f"{student_id}"
            else:
                label = "Unknown"

            cv2.putText(frame, label, (30, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        cv2.imshow("Attendance System", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("👋 Recognition stopped.")


if __name__ == "__main__":
    main()
