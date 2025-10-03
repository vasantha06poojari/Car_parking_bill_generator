import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk
from reportlab.pdfgen import canvas
import os

DB_PATH = "carparking.db"

# ✅ Fetch bill details for a specific vehicle ID
def get_bill_by_id(vehicle_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, plate_text, entry_time, exit_time, duration, charge FROM parking_records WHERE id=?", (vehicle_id,))
    record = c.fetchone()
    conn.close()
    if record:
        return {
            "id": record[0],
            "plate_text": record[1],
            "entry_time": record[2],
            "exit_time": record[3],
            "duration": record[4],
            "charge": record[5]
        }
    return None

# 🧾 Save bill as PDF
def save_as_pdf(bill):
    save_dir = "Bills"
    os.makedirs(save_dir, exist_ok=True)
    filename = os.path.join(save_dir, f"Parking_Bill_{bill['id']}.pdf")

    # Using reportlab to create a PDF
    c = canvas.Canvas(filename)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, 800, "Parking Bill")
    c.setFont("Helvetica", 12)
    y = 770
    for key, value in bill.items():
        c.drawString(100, y, f"{key.replace('_', ' ').title()}: {value}")
        y -= 25
    c.save()

    messagebox.showinfo("Saved", f"Bill saved as {filename}")
    os.startfile(filename)

# 💡 Display bill for the entered vehicle ID
def show_latest_bill():
    vehicle_id = entry_id.get().strip()

    if not vehicle_id.isdigit():
        messagebox.showwarning("Invalid Input", "Please enter a valid numeric Vehicle ID.")
        return

    bill = get_bill_by_id(vehicle_id)
    if bill:
        # Create and display the bill on the platform
        for widget in scrollable_frame.winfo_children():
            widget.destroy()

        title = tk.Label(scrollable_frame, text="Parking Bill", font=("Helvetica", 18, "bold"), fg="#fff", bg="#4CAF50")
        title.pack(pady=(0, 10), fill='x')

        for key, value in bill.items():
            row = tk.Label(scrollable_frame, text=f"{key.replace('_', ' ').title()}: {value}", font=("Segoe UI", 12), bg="#f4f7f6", padx=10, pady=5)
            row.pack(fill='x', padx=10, pady=5)

        save_btn = ttk.Button(scrollable_frame, text="Save as PDF", command=lambda: save_as_pdf(bill))
        save_btn.pack(pady=15, fill='x', padx=10)
        

        tk_canvas.configure(scrollregion=tk_canvas.bbox("all"))
    else:
        messagebox.showinfo("No Records", "No parking records found for this vehicle ID.")

# 💡 Refresh and generate next bill
def refresh_and_generate_bill():
    # Reset the input and clear the previous bill details
    entry_id.delete(0, tk.END)
    for widget in scrollable_frame.winfo_children():
        widget.destroy()

# 🖼️ GUI Setup
root = tk.Tk()
root.title("Automated Car Parking Bill Generator")
root.geometry("600x650")  # Increase the height to give more space

# 🖼️ Background image
bg_image = Image.open("parking_background.jpg")  # Replace with your image path
bg_image = bg_image.resize((600, 650), Image.Resampling.LANCZOS)  # Resize to fit screen
bg_photo = ImageTk.PhotoImage(bg_image)
bg_label = tk.Label(root, image=bg_photo)
bg_label.place(x=0, y=0, relwidth=1, relheight=1)

# 🧭 Optional Icon
try:
    root.iconbitmap("car_icon.ico")
except Exception:
    pass

# Configure the style for the green buttons with green text
style = ttk.Style()
style.configure("GreenButton.TButton", background="green", foreground="green", font=("Segoe UI", 14, "bold"), padding=10)

# Stylish frame for input
frame = tk.Frame(root, bg="#ffffff", padx=20, pady=20)
frame.place(relx=0.5, rely=0.1, anchor="n", relwidth=0.8)

label_title = tk.Label(frame, text="Enter Vehicle ID to Generate Bill", font=("Helvetica", 16, "bold"), bg="#ffffff")
label_title.grid(row=0, column=0, columnspan=2, pady=(0, 10))

# Vehicle ID input field with enhanced styling
tk.Label(frame, text="Vehicle ID:", bg="#ffffff", font=("Segoe UI", 12)).grid(row=1, column=0, sticky="e", padx=5, pady=5)
entry_id = ttk.Entry(frame, width=30, font=("Segoe UI", 12))
entry_id.grid(row=1, column=1, pady=5)

# Beautiful button to generate the bill
submit_btn = ttk.Button(frame, text="Generate Bill", command=show_latest_bill, width=20, style="GreenButton.TButton")
submit_btn.grid(row=2, column=0, columnspan=2, pady=20)

# Refresh button to allow generating another bill
refresh_btn = ttk.Button(frame, text="Generate Another Bill", command=refresh_and_generate_bill, width=20, style="GreenButton.TButton")
refresh_btn.grid(row=3, column=0, columnspan=2, pady=10)

# Frame to show bill with refined aesthetics
bill_frame = tk.Frame(root, bg="#ffffff", padx=20, pady=20, relief="solid", bd=2)
bill_frame.place(relx=0.5, rely=0.55, relwidth=0.9, relheight=0.3, anchor="n")

# Add a scrollable canvas for bill details
tk_canvas = tk.Canvas(bill_frame, bg="#ffffff")
scroll_y = tk.Scrollbar(bill_frame, orient="vertical", command=tk_canvas.yview)
scrollable_frame = tk.Frame(tk_canvas, bg="#ffffff")

# Configure canvas and scrollbar
tk_canvas.configure(yscrollcommand=scroll_y.set)
scroll_y.pack(side="right", fill="y")
tk_canvas.pack(side="left", fill="both", expand=True)
tk_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

# Update the scrollable frame's size
def update_scrollregion(event):
    tk_canvas.configure(scrollregion=tk_canvas.bbox("all"))

scrollable_frame.bind("<Configure>", update_scrollregion)

root.mainloop()
