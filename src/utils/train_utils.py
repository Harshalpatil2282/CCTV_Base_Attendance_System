import os
import cv2
import face_recognition
import pickle

# --------------------
# Paths (always relative to project root, not src/)
# --------------------
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATASET_PATH = os.path.join(BASE_DIR, "dataset")          # dataset folder at project root
MODELS_DIR = os.path.join(BASE_DIR, "models")
ENCODINGS_PATH = os.path.join(MODELS_DIR, "encodings.pkl")


def train_model():
    """
    Reads all student images from dataset folder, generates encodings,
    and saves them into encodings.pkl for fast recognition.
    """

    known_encodings = []
    known_ids = []
    known_names = []

    # Ensure dataset exists
    if not os.path.exists(DATASET_PATH):
        print(f"❌ Dataset folder not found: {DATASET_PATH}")
        return

    # Loop through dataset
    for student_id in os.listdir(DATASET_PATH):
        student_path = os.path.join(DATASET_PATH, student_id)

        if not os.path.isdir(student_path):
            continue

        for img_file in os.listdir(student_path):
            img_path = os.path.join(student_path, img_file)

            # Load image
            image = cv2.imread(img_path)
            if image is None:
                print(f"⚠️ Could not read image {img_path}, skipping...")
                continue

            rgb_img = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

            # Get face encodings
            encodings = face_recognition.face_encodings(rgb_img)
            if len(encodings) > 0:
                known_encodings.append(encodings[0])
                known_ids.append(student_id)
                known_names.append(student_id)  # TODO: replace with DB name if needed
                print(f"✅ Processed {img_file} for student {student_id}")
            else:
                print(f"⚠️ No face found in {img_file}, skipping...")

    # Save encodings
    data = {"encodings": known_encodings, "ids": known_ids, "names": known_names}
    os.makedirs(MODELS_DIR, exist_ok=True)

    with open(ENCODINGS_PATH, "wb") as f:
        pickle.dump(data, f)

    print(f"✅ Training completed. Encodings saved to {ENCODINGS_PATH}")


def load_trained_model():
    """Loads trained face encodings."""
    if not os.path.exists(ENCODINGS_PATH):
        print("❌ No trained model found. Please run training first.")
        return None

    with open(ENCODINGS_PATH, "rb") as f:
        data = pickle.load(f)

    print("✅ Model loaded successfully.")
    return data


if __name__ == "__main__":
    train_model()
