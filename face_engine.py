import os
import cv2
import face_recognition

DATASET_DIR = "dataset"


def load_known_faces():
    encodings = []
    names = []

    os.makedirs(DATASET_DIR, exist_ok=True)

    for student_name in os.listdir(DATASET_DIR):
        folder = os.path.join(DATASET_DIR, student_name)
        if not os.path.isdir(folder):
            continue

        for filename in os.listdir(folder):
            if not filename.lower().endswith((".jpg", ".jpeg", ".png")):
                continue

            path = os.path.join(folder, filename)

            try:
                image = face_recognition.load_image_file(path)
                faces = face_recognition.face_encodings(image)

                if faces:
                    encodings.append(faces[0])
                    names.append(student_name)
            except Exception as exc:
                print(f"Skipping {path}: {exc}")

    print(f"Loaded {len(encodings)} face sample(s).")
    return encodings, names


def recognize_faces(frame, known_encodings, known_names):
    small = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

    locations = face_recognition.face_locations(rgb, model="hog")
    encodings = face_recognition.face_encodings(rgb, locations)

    results = []

    for encoding, location in zip(encodings, locations):
        name = "Unknown"

        if known_encodings:
            distances = face_recognition.face_distance(
                known_encodings, encoding
            )
            best = distances.argmin()

            if distances[best] <= 0.50:
                name = known_names[best]

        top, right, bottom, left = location
        location_original = (
            top * 2, right * 2, bottom * 2, left * 2
        )

        results.append({
            "name": name,
            "location": location_original
        })

    return results
