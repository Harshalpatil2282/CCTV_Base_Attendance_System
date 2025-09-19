import cv2
cap = cv2.VideoCapture(0)  # 0 = default webcam; replace with RTSP URL for CCTV
ret, frame = cap.read()
print(ret, frame.shape)
cap.release()