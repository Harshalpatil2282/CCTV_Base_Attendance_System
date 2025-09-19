# preprocess.py
import os
from PIL import Image
import torch
from facenet_pytorch import MTCNN
from torchvision.transforms import ToPILImage

def main():
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    raw_dir = os.path.join(base, 'dataset')
    out_dir = os.path.join(base, 'aligned')
    os.makedirs(out_dir, exist_ok=True)

    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    mtcnn = MTCNN(image_size=160, margin=0, keep_all=False, device=device)

    for person in sorted(os.listdir(raw_dir)):
        p_in = os.path.join(raw_dir, person)
        if not os.path.isdir(p_in):
            continue

        p_out = os.path.join(out_dir, person)
        os.makedirs(p_out, exist_ok=True)

        for fname in sorted(os.listdir(p_in)):
            if not fname.lower().endswith(('.jpg', '.png', '.jpeg')):
                continue

            src = os.path.join(p_in, fname)
            try:
                img = Image.open(src).convert('RGB')
            except Exception as e:
                print('❌ ERROR opening', src, e)
                continue

            try:
                face = mtcnn(img)
                if face is None:
                    print('⚠️ No face found in', src)
                    continue

                # mtcnn returns a tensor; convert to PIL
                if isinstance(face, torch.Tensor):
                    face_img = ToPILImage()(face)
                else:
                    face_img = face

                out_path = os.path.join(p_out, fname)
                face_img.save(out_path)

            except Exception as e:
                print('❌ Failed processing', src, e)

    print('✅ Preprocessing complete. Aligned faces saved in', out_dir)

if __name__ == '__main__':
    main()
