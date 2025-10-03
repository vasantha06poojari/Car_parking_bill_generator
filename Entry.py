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

# ✅ Set Tesseract executable path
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

# ⚠️ Drop existing table to remove UNIQUE constraint (only needed once)
c.execute("DROP TABLE IF EXISTS parking_records")
conn.commit()

# ✅ Create table without UNIQUE constraint on plate_text
c.execute('''
    CREATE TABLE parking_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plate_text TEXT NOT NULL,
        entry_time TEXT,
        exit_time TEXT,
        duration REAL,
        charge REAL
    )
''')
conn.commit()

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

# ✅ Valid Indian number plate pattern (e.g., KA01AB1234)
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
            continue

        plate_region_gray = preprocess_plate(plate_region)
        cv2.imshow("Detected Plate", plate_region_gray)
        cv2.waitKey(500)

        custom_config = '--psm 7 --oem 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
        plate_text = pytesseract.image_to_string(plate_region_gray, config=custom_config)
        plate_text = ''.join(filter(str.isalnum, plate_text)).upper()

        if not re.match(valid_plate_pattern, plate_text):
            print(f"❌ Ignored invalid plate: {plate_text}")
            continue

        # ✅ Check if the vehicle is already inside
        c.execute("SELECT entry_time FROM parking_records WHERE plate_text = ? AND exit_time IS NULL", (plate_text,))
        entry_record = c.fetchone()

        if entry_record:
            print(f"🚗 Vehicle {plate_text} is already inside.")
        else:
            # ✅ Insert new entry
            entry_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            c.execute("INSERT INTO parking_records (plate_text, entry_time) VALUES (?, ?)", (plate_text, entry_time))
            conn.commit()
            print(f"✅ Vehicle {plate_text} entered at {entry_time}.")

        # ✅ Stop execution after detecting a number plate
        cap.release()
        cv2.destroyAllWindows()
        conn.close()
        exit()

    cv2.imshow('Camera - Entry Detection', frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# ✅ Cleanup
cap.release()
cv2.destroyAllWindows()
conn.close()
print("🔴 Camera Closed. Database connection closed.")
