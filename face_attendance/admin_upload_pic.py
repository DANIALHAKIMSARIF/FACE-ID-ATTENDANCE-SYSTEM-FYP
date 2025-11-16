import tkinter as tk
from tkinter import filedialog, messagebox
import cv2
import os
import face_recognition
import shutil

# === CONFIGURATION ===
KNOWN_FACES_DIR = "/home/rpi4/face_attendance/known_faces"
ADMIN_PASSWORD = "admin123"  # Change this to a secure password

# === FUNCTIONS ===
def validate_and_save(image_path, name):
    image = face_recognition.load_image_file(image_path)
    encodings = face_recognition.face_encodings(image)
    if not encodings:
        os.remove(image_path)
        messagebox.showerror("No Face Found", "No face detected in the image.")
        return False

    dest_path = os.path.join(KNOWN_FACES_DIR, f"{name}.jpg")
    shutil.move(image_path, dest_path)
    messagebox.showinfo("Success", f"✅ Face for '{name}' added successfully!")
    return True

def upload_image():
    if not check_admin():
        return
    name = name_entry.get().strip()
    if not name:
        messagebox.showerror("Missing Name", "Please enter a name.")
        return

    file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.jpg *.jpeg *.png")])
    if not file_path:
        return

    temp_path = os.path.join(KNOWN_FACES_DIR, f"temp_{name}.jpg")
    shutil.copy(file_path, temp_path)
    validate_and_save(temp_path, name)

def capture_image():
    if not check_admin():
        return
    name = name_entry.get().strip()
    if not name:
        messagebox.showerror("Missing Name", "Please enter a name.")
        return

    cap = cv2.VideoCapture(0)
    messagebox.showinfo("Webcam", "Press 's' to capture, 'q' to quit.")

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        cv2.imshow("Capture Face", frame)
        key = cv2.waitKey(1)
        if key == ord("s"):
            temp_path = os.path.join(KNOWN_FACES_DIR, f"temp_{name}.jpg")
            cv2.imwrite(temp_path, frame)
            cap.release()
            cv2.destroyAllWindows()
            validate_and_save(temp_path, name)
            break
        elif key == ord("q"):
            cap.release()
            cv2.destroyAllWindows()
            break

def check_admin():
    entered_password = password_entry.get()
    if entered_password != ADMIN_PASSWORD:
        messagebox.showerror("Access Denied", "Incorrect admin password.")
        return False
    return True

# === GUI SETUP ===
window = tk.Tk()
window.title("Admin Face Uploader")

tk.Label(window, text="🔐 Admin Password:").pack()
password_entry = tk.Entry(window, show="*")
password_entry.pack()

tk.Label(window, text="👤 Person's Name:").pack()
name_entry = tk.Entry(window)
name_entry.pack()

tk.Button(window, text="📁 Upload Image File", command=upload_image).pack(pady=5)
tk.Button(window, text="📷 Capture from Webcam", command=capture_image).pack(pady=5)

window.mainloop()