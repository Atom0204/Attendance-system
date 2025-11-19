from flask import Flask, render_template, jsonify, Response, request
import cv2
import face_recognition
import numpy as np
import os
from datetime import datetime
import json
from pathlib import Path

app = Flask(__name__)

# Configuration
KNOWN_FACES_DIR = "known_faces"
ATTENDANCE_FILE = "attendance.json"

# Initialize known faces
known_face_encodings = []
known_face_names = []

def load_known_faces():
    """Load and encode all known faces from the known_faces directory"""
    global known_face_encodings, known_face_names
    known_face_encodings = []
    known_face_names = []
    
    if not os.path.exists(KNOWN_FACES_DIR):
        os.makedirs(KNOWN_FACES_DIR)
        return
    
    for person_name in os.listdir(KNOWN_FACES_DIR):
        person_dir = os.path.join(KNOWN_FACES_DIR, person_name)
        if not os.path.isdir(person_dir):
            continue
            
        for image_name in os.listdir(person_dir):
            image_path = os.path.join(person_dir, image_name)
            image = face_recognition.load_image_file(image_path)
            face_encodings = face_recognition.face_encodings(image)
            
            if face_encodings:
                known_face_encodings.append(face_encodings[0])
                known_face_names.append(person_name)

def load_attendance():
    """Load attendance records from JSON file"""
    if os.path.exists(ATTENDANCE_FILE):
        with open(ATTENDANCE_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_attendance(attendance):
    """Save attendance records to JSON file"""
    with open(ATTENDANCE_FILE, 'w') as f:
        json.dump(attendance, f, indent=2)

def mark_attendance(name):
    """Mark attendance for a person"""
    attendance = load_attendance()
    today = datetime.now().strftime("%Y-%m-%d")
    
    if today not in attendance:
        attendance[today] = {}
    
    if name not in attendance[today]:
        attendance[today][name] = {
            "time": datetime.now().strftime("%H:%M:%S"),
            "status": "Present"
        }
        save_attendance(attendance)
        return True
    return False

def generate_frames():
    """Generate video frames with face recognition"""
    camera = cv2.VideoCapture(0)
    
    # Load known faces once
    load_known_faces()
    
    face_locations = []
    face_encodings = []
    face_names = []
    process_this_frame = True
    marked_faces = set()
    
    while True:
        ret, frame = camera.read()
        
        if not ret:
            break
        
        # Resize frame for faster processing
        small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
        rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
        
        # Process every other frame for performance
        if process_this_frame:
            face_locations = face_recognition.face_locations(rgb_small_frame)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
            face_names = []
            
            for face_encoding in face_encodings:
                matches = face_recognition.compare_faces(known_face_encodings, face_encoding, tolerance=0.6)
                name = "Unknown"
                confidence = 0
                
                face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)
                if len(face_distances) > 0:
                    best_match_index = np.argmin(face_distances)
                    if matches[best_match_index]:
                        name = known_face_names[best_match_index]
                        confidence = 1 - face_distances[best_match_index]
                        
                        # Mark attendance automatically
                        if name not in marked_faces:
                            mark_attendance(name)
                            marked_faces.add(name)
                
                face_names.append((name, confidence))
        
        process_this_frame = not process_this_frame
        
        # Display results
        for (top, right, bottom, left), (name, confidence) in zip(face_locations, face_names):
            top *= 4
            right *= 4
            bottom *= 4
            left *= 4
            
            # Color for rectangle and text
            if name == "Unknown":
                color = (0, 0, 255)  # Red for unknown
            else:
                color = (0, 255, 0)  # Green for known
            
            # Draw box
            cv2.rectangle(frame, (left, top), (right, bottom), color, 3)
            
            # Draw label
            label = f"{name}" if name != "Unknown" else "Unknown"
            if name != "Unknown":
                label += f" ({confidence:.2f})"
            
            cv2.rectangle(frame, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
            cv2.putText(frame, label, (left + 6, bottom - 6), cv2.FONT_HERSHEY_DUPLEX, 0.6, (255, 255, 255), 1)
        
        # Encode frame to JPEG
        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
    
    camera.release()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/attendance')
def get_attendance():
    attendance = load_attendance()
    today = datetime.now().strftime("%Y-%m-%d")
    today_attendance = attendance.get(today, {})
    return jsonify(today_attendance)

@app.route('/api/reload-faces', methods=['POST'])
def reload_faces():
    load_known_faces()
    return jsonify({"status": "success", "message": f"Loaded {len(known_face_names)} faces"})

@app.route('/api/statistics')
def get_statistics():
    attendance = load_attendance()
    today = datetime.now().strftime("%Y-%m-%d")
    today_count = len(attendance.get(today, {}))
    total_people = len(known_face_names)
    
    return jsonify({
        "present_today": today_count,
        "total_people": total_people,
        "absent": total_people - today_count
    })

if __name__ == '__main__':
    load_known_faces()
    app.run(debug=True, host='0.0.0.0', port=5000)