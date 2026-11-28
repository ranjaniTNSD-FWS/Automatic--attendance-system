# AMAS - Professional Automatic Face Recognition Attendance System

## Stack
- Python + Flask
- face_recognition + dlib
- OpenCV
- SQLite
- HTML/CSS/JavaScript

## Folder structure
AMAS/
  app.py
  database.py
  face_engine.py
  requirements.txt
  dataset/
  templates/
  static/

## Run
1. Open terminal in the AMAS folder.
2. `pip install -r requirements.txt`
3. `python app.py`
4. Open http://127.0.0.1:5000

## Student / face setup
1. Open Students.
2. Add a student with name and register number.
3. Upload 3-5 clear JPG/PNG face photos.
4. Open Face Recognition.
5. Click Reload Dataset.
6. Start Camera -> Recognize & Mark.

Attendance is stored once per student per day. Reports can be filtered by month and daily attendance can be exported as CSV.

IMPORTANT: Rename the old local file `face_recognition.py` to `face_engine.py`; never keep a project file named `face_recognition.py` because it can shadow the installed package.
