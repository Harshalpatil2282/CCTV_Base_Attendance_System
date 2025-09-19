# data_collection.py

import os
import cv2
import argparse

def access_source(source_str):
    # convert '0' to int index
    try:
        source = int(source_str)
    except Exception:
        source = source_str
    return source


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', default='0', help='Camera source: 0 (webcam) or rtsp URL')
    parser.add_argument('--student_id', required=True, help='Student id (use unique roll number)')
    parser.add_argument('--name', default='', help='Optional student name')
    parser.add_argument('--count', type=int, default=40, help='Number of frames to capture')
    parser.add_argument('--out', default='../dataset', help='Output base directory (relative to src/)')
    args = parser.parse_args()

    source = access_source(args.source)
    out_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), args.out))
    person_dir = os.path.join(out_dir, args.student_id)
    os.makedirs(person_dir, exist_ok=True)

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        print('ERROR: Cannot open camera/source:', source)
        return

    print('Press "c" to capture frame for the student. Press "q" to quit early.')
    saved = len([f for f in os.listdir(person_dir) if f.lower().endswith('.jpg')])

    while saved < args.count:
        ret, frame = cap.read()
        if not ret:
            print('Frame not received. Check camera/RTSP connection.')
            break

        disp = frame.copy()
        cv2.putText(
            disp,
            f'{args.student_id} saved:{saved}/{args.count}',
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )
        cv2.imshow('capture (press c to capture)', disp)

        k = cv2.waitKey(1) & 0xFF
        if k == ord('c'):
            fname = os.path.join(person_dir, f'{args.student_id}_{saved:03d}.jpg')
            cv2.imwrite(fname, frame)
            saved += 1
            print('Saved', fname)
        elif k == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
