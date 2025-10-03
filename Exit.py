import cv2
import pytesseract
import sqlite3
import datetime
import os
import sys
import numpy as np
import re

# ✅ Fix UnicodeEncodeError for Windows CMD/Powershell
sys.stdout.reconfigure(encoding='utf-8')

# ✅ Ensure Tesseract is installed & set the correct path
TESSERACT_PATH = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
else:
    print("⚠️ Error: Tesseract is not installed or path is incorrect!")
    exit()

# ✅ Connect to SQLite Database
DB_PATH = "carparking.db"
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# ✅ Load Haar Cascade for number plate detection
plate_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_russian_plate_number.xml')

# ✅ Open the Camera
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("⚠️ Error: Could not open camera.")
    exit()

# ✅ Preprocess Image for OCR
def preprocess_plate(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.bilateralFilter(gray, 11, 17, 17)
    gray = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 13, 3)
    kernel = np.ones((3, 3), np.uint8)
    gray = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel)
    return gray

# ✅ Regex Pattern for Valid Indian Number Plates (XX00XX0000)
valid_plate_pattern = r'^[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}$'

while True:
    ret, frame = cap.read()
    if not ret:
        print("⚠️ Error: Failed to capture image.")
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    plates = plate_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 50))

    for (x, y, w, h) in plates:
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        plate_region = frame[y:y + h, x:x + w]

        if plate_region is None or plate_region.size == 0:
            continue  # Skip empty plates

        plate_region_gray = preprocess_plate(plate_region)
        cv2.imshow("Detected Plate", plate_region_gray)
        cv2.waitKey(500)

        custom_config = '--psm 7 --oem 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
        plate_text = pytesseract.image_to_string(plate_region_gray, config=custom_config)
        plate_text = ''.join(filter(str.isalnum, plate_text))

        if not re.match(valid_plate_pattern, plate_text):
            continue  # Ignore invalid plates

        # ✅ Check for active entry record
        c.execute("SELECT id, entry_time FROM parking_records WHERE plate_text = ? AND exit_time IS NULL", (plate_text,))
        record = c.fetchone()

        if record:
            car_id, entry_time = record
            exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            entry_dt = datetime.datetime.strptime(entry_time, "%Y-%m-%d %H:%M:%S")
            exit_dt = datetime.datetime.strptime(exit_time, "%Y-%m-%d %H:%M:%S")
            total_seconds = (exit_dt - entry_dt).total_seconds()
            minutes = int(total_seconds // 60)
            hours = minutes // 60
            remaining_minutes = minutes % 60
            formatted_duration = f"{hours} hours {remaining_minutes} minutes"
            charge = round(minutes * 2.5, 2)

            # ✅ Update exit time, duration, and charge
            c.execute("UPDATE parking_records SET exit_time = ?, duration = ?, charge = ? WHERE id = ?",
                      (exit_time, formatted_duration, charge, car_id))
            conn.commit()

            print(f"🚗 Vehicle ID: {car_id}, Plate: {plate_text}, Duration: {formatted_duration}, Charge: ₹{charge}")
        else:
            print(f"⚠️ No entry record found for vehicle {plate_text}.")

        # ✅ Exit after detection
        cap.release()
        cv2.destroyAllWindows()
        conn.close()
        exit()

    cv2.imshow('Camera - Exit Detection', frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# ✅ Cleanup
cap.release()
cv2.destroyAllWindows()
conn.close()
print("🔴 Camera Closed. Database connection closed.")
