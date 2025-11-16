import face_recognition
import cv2
import numpy as np
import os
import time
import RPi.GPIO as GPIO
from datetime import datetime

# === CONFIGURATION ===
KNOWN_FACES_DIR = "/home/rpi4/face_attendance/known_faces"
LOGS_DIR = "/home/rpi4/face_attendance/logs"
TOLERANCE = 0.6
MODEL = "hog"
FRAME_SKIP = 5

# === BUZZER SETUP ===
BUZZER_PIN = 18  # Change to your actual GPIO pin
GPIO.setmode(GPIO.BCM)
GPIO.setup(BUZZER_PIN, GPIO.OUT)

# === LOAD KNOWN FACES ===
print("🔍 Loading known faces...")
known_faces = []
known_names = []

for filename in os.listdir(KNOWN_FACES_DIR):
    if filename.lower().endswith((".jpg", ".png", ".jpeg")):
        image_path = os.path.join(KNOWN_FACES_DIR, filename)
        try:
            image = face_recognition.load_image_file(image_path)
            encodings = face_recognition.face_encodings(image)
            if encodings:
                known_faces.append(encodings[0])
                known_names.append(os.path.splitext(filename)[0])
            else:
                print(f"⚠️ No face found in {filename}, skipping.")
        except Exception as e:
            print(f"❌ Error with {filename}: {e}")

# === INITIALIZE ATTENDANCE LOG ===
attendance_log = {}
video = cv2.VideoCapture(0)
print("📷 Starting face recognition... Press 'q' to quit.")

frame_count = 0

while True:
    ret, frame = video.read()
    if not ret:
        break

    frame_count += 1
    if frame_count % FRAME_SKIP != 0:
        cv2.imshow("Face Attendance", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
        continue

    # Resize frame for detection only
    small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
    rgb_small_frame = small_frame[:, :, ::-1]

    # Detect face locations in small frame
    face_locations_small = face_recognition.face_locations(rgb_small_frame, model=MODEL)

    # Scale locations back to full frame
    face_locations = [(top*4, right*4, bottom*4, left*4) for top, right, bottom, left in face_locations_small]

    # Compute encodings using full-size frame and scaled locations
    face_encodings = face_recognition.face_encodings(frame, face_locations)

    for face_encoding, face_location in zip(face_encodings, face_locations):
        distances = face_recognition.face_distance(known_faces, face_encoding)
        best_match_index = np.argmin(distances)
        name = "Unknown"

        if distances[best_match_index] < TOLERANCE:
            name = known_names[best_match_index]
            if name not in attendance_log:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                attendance_log[name] = timestamp
                print(f"✅ {name} marked present at {timestamp}")

                # === BUZZER TRIGGER ===
                GPIO.output(BUZZER_PIN, GPIO.HIGH)
                time.sleep(0.2)
                GPIO.output(BUZZER_PIN, GPIO.LOW)

        top_left = (face_location[3], face_location[0])
        bottom_right = (face_location[1], face_location[2])
        color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
        cv2.rectangle(frame, top_left, bottom_right, color, 2)
        cv2.putText(frame, name, (top_left[0], top_left[1] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

    cv2.imshow("Face Attendance", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

video.release()
cv2.destroyAllWindows()
GPIO.cleanup()

# === SAVE ATTENDANCE LOG TO /home/rpi4/face_attendance/logs/YYYY-MM-DD.txt ===
os.makedirs(LOGS_DIR, exist_ok=True)
log_filename = datetime.now().strftime("%Y-%m-%d") + ".txt"
log_path = os.path.join(LOGS_DIR, log_filename)

with open(log_path, "w") as f:
    for name, timestamp in attendance_log.items():
        f.write(f"{name},{timestamp}\n")

print(f"📝 Attendance saved to {log_path}")
