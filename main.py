import cv2
import easyocr
import re
import mysql.connector
import tkinter as tk
from tkinter import messagebox
import threading
import sys


harcascade = "model/plat-80-25stage.xml"

con = mysql.connector.connect(
    host="localhost", user="root",
    password="", database="database_perumahan"
)
cursor = con.cursor()


reader = easyocr.Reader(['en'])


root = tk.Tk()
root.withdraw()  


cap = cv2.VideoCapture(0)
cap.set(3, 640)  # Width
cap.set(4, 480)  # Height

min_area = 600

running = True

def stop_camera():
    """Stop the camera feed and close all windows."""
    global running
    running = False  

    
    if cap.isOpened():
        cap.release()
    cv2.destroyAllWindows()

    stop_button.destroy()  
    root.quit()  

def show_toplevel(table, re_cleaned_text):
    def display_message():
        message_window = tk.Toplevel()
        message_window.title("Car Details")

        if table:
            message = ""
            for row in table:
                message += (
                    f"Plate Number: {row[0]}\n"
                    f"Resident ID: {row[1]}\n"
                    f"Car Type: {row[2]}\n"
                    f"Color: {row[3]}\n"
                    f"Resident Name: {row[5]}\n"
                    f"Resident Address: {row[6]}\n"
                    f"Resident Photo: {row[7]}\n\n"
                )
        else:
            message = f"The plate number [{re_cleaned_text}] is not found in the database."

        tk.Label(message_window, text=message, justify="left", anchor="w").pack(pady=10)
        tk.Button(message_window, text="OK", command=message_window.destroy).pack(pady=5)

    root.after(0, display_message)

def process_frame():
    global cap, cursor, con, running

    plate_cascade = cv2.CascadeClassifier(harcascade)

    while running:
        success, img = cap.read()
        if not success:
            break

        img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        plates = plate_cascade.detectMultiScale(img_gray, 1.1, 4)

        for (x, y, w, h) in plates:
            area = w * h
            if area > min_area:
                cv2.rectangle(img, (x+1, y+1), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(img, "Number Plate", (x, y-5),
                            cv2.FONT_HERSHEY_COMPLEX_SMALL, 1, (255, 0, 255), 2)

                img_roi = img[y: y+h, x:x+w]
                cv2.imshow("ROI", img_roi)

        if running:
            cv2.imshow("Result", img)
        else:
            break

        if cv2.waitKey(1) & 0xFF == ord('s'):
            cv2.imwrite("plates/scanned_img_0.jpg", img_roi)
            text_ocr = reader.readtext(img_roi)
            combined_text = ' '.join(entry[1].strip() for entry in text_ocr)
            cleaned_text = ' '.join(combined_text.split()[:-1])
            re_cleaned_text = re.sub(r'\s*\d+$', '', cleaned_text)

            query2 = f"""
                SELECT c.*, r.* 
                FROM cardetails c 
                JOIN ResidentDetails r 
                ON c.ResidentID = r.ResidentID 
                WHERE c.LicensePlate LIKE '{re_cleaned_text}'
            """
            cursor.execute(query2)
            table = cursor.fetchall()

            show_toplevel(table, re_cleaned_text)


    cursor.close()
    con.close()
    cap.release()
    cv2.destroyAllWindows()


threading.Thread(target=process_frame, daemon=True).start()

stop_button = tk.Toplevel()
stop_button.title("Control Panel")
tk.Button(stop_button, text="Stop Camera", command=stop_camera).pack(pady=20)

root.mainloop()
