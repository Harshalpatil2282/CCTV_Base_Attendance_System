# # train.py
# import os
# import torch
# from torchvision import transforms
# from facenet_pytorch import InceptionResnetV1
# from PIL import Image
# import numpy as np
# from sklearn.svm import SVC
# import joblib
# from tqdm import tqdm

# def load_aligned(aligned_dir):
#     """Load aligned dataset paths and labels"""
#     X, y = [], []
#     for person in sorted(os.listdir(aligned_dir)):
#         p = os.path.join(aligned_dir, person)
#         if not os.path.isdir(p):
#             continue
#         for fname in os.listdir(p):
#             if not fname.lower().endswith(('.jpg', '.jpeg', '.png')):
#                 continue
#             X.append(os.path.join(p, fname))
#             y.append(person)
#     return X, y

# def main(method='svm'):
#     base = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
#     aligned_dir = os.path.join(base, 'aligned')
#     out_dir = os.path.join(base, 'embeddings')
#     os.makedirs(out_dir, exist_ok=True)

#     device = 'cuda' if torch.cuda.is_available() else 'cpu'

#     # Load pretrained FaceNet model
#     resnet = InceptionResnetV1(pretrained='vggface2').eval().to(device)

#     # Preprocessing transform
#     transform = transforms.Compose([
#         transforms.Resize((160, 160)),
#         transforms.ToTensor(),
#         transforms.Normalize([0.5, 0.5, 0.5], [0.5, 0.5, 0.5])  # fixed normalization
#     ])

#     # Load aligned dataset
#     X_paths, y = load_aligned(aligned_dir)
#     embeddings = []

#     for path in tqdm(X_paths, desc="Embedding faces"):
#         try:
#             img = Image.open(path).convert('RGB')
#         except Exception as e:
#             print(f"❌ Failed to open {path}: {e}")
#             continue

#         img_tensor = transform(img).unsqueeze(0).to(device)

#         with torch.no_grad():
#             emb = resnet(img_tensor).cpu().numpy()
#         embeddings.append(emb[0])

#     embeddings = np.array(embeddings)
#     y = np.array(y)

#     # Save embeddings + labels
#     np.save(os.path.join(out_dir, "embeddings.npy"), embeddings)
#     np.save(os.path.join(out_dir, "labels.npy"), y)

#     # Train classifier
#     if method == 'svm':
#         clf = SVC(kernel='linear', probability=True)
#     else:
#         raise ValueError("Only 'svm' is supported right now.")

#     clf.fit(embeddings, y)

#     # Save trained model
#     model_path = os.path.join(out_dir, "classifier.pkl")
#     joblib.dump(clf, model_path)

#     print(f"✅ Training complete. Model saved to {model_path}")

# if __name__ == '__main__':
#     main()






# train.py
import os
import torch
from torchvision import transforms
from facenet_pytorch import InceptionResnetV1
from PIL import Image
import numpy as np
from sklearn.svm import SVC
import joblib
from tqdm import tqdm

# --------------------
# Load aligned images and labels (student_id only)
# --------------------
def load_aligned(aligned_dir):
    X = []
    y = []
    for student_id in sorted(os.listdir(aligned_dir)):
        student_dir = os.path.join(aligned_dir, student_id)
        if not os.path.isdir(student_dir):
            continue
        for fname in os.listdir(student_dir):
            if not fname.lower().endswith(('.jpg', '.jpeg', '.png')):
                continue
            X.append(os.path.join(student_dir, fname))
            y.append(student_id)  # Use student_id only
    return X, y

# --------------------
# Training
# --------------------
def main(method='svm'):
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    aligned_dir = os.path.join(base, 'aligned')
    out_dir = os.path.join(base, 'embeddings')
    os.makedirs(out_dir, exist_ok=True)

    device = 'cuda' if torch.cuda.is_available() else 'cpu'

    # Load pretrained FaceNet model
    resnet = InceptionResnetV1(pretrained='vggface2').eval().to(device)

    # Image preprocessing
    transform = transforms.Compose([
        transforms.Resize((160, 160)),
        transforms.ToTensor(),
        transforms.Normalize([0.5], [0.5])
    ])

    # Load dataset
    X_paths, y = load_aligned(aligned_dir)
    embeddings = []

    for path in tqdm(X_paths, desc="Embedding faces"):
        img = Image.open(path).convert('RGB')
        img_tensor = transform(img).unsqueeze(0).to(device)
        with torch.no_grad():
            emb = resnet(img_tensor).cpu().numpy()
        embeddings.append(emb[0])

    embeddings = np.array(embeddings)
    y = np.array(y)

    # Save embeddings + labels
    np.save(os.path.join(out_dir, "embeddings.npy"), embeddings)
    np.save(os.path.join(out_dir, "labels.npy"), y)

    # Train classifier
    if method == 'svm':
        clf = SVC(kernel='linear', probability=True)
    else:
        raise ValueError("Only 'svm' is supported.")

    # Check number of classes
    unique_classes = np.unique(y)
    if len(unique_classes) < 2:
        print("⚠️  Need at least 2 students to train the classifier. Training skipped.")
        return

    clf.fit(embeddings, y)
    joblib.dump(clf, os.path.join(out_dir, "classifier.pkl"))
    print("✅ Training complete. Model saved to", out_dir)

if __name__ == '__main__':
    main()
