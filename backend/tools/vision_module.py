import os
import cv2
import mediapipe as mp
import time
import math
import numpy as np
import keyboard
import pytesseract
from ultralytics import YOLO
from pynput.mouse import Button, Controller as MouseController
from pynput.keyboard import Controller as KeyController, Key

# --- SPEED & SYSTEM OPTIMIZATIONS ---
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
mouse = MouseController()
keyboard_ctrl = KeyController()

# Lazy-load the YOLO model (Nano version for 5G performance)
# This will download 'yolov8n.pt' automatically on the first run
model = YOLO('yolov8n.pt') 

# Tesseract Path - Ensure this matches your installation
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def advanced_vision_task(task_type="presence", scan_time="5"):
    """
    Myra Multi-Modal Vision System.
    Types: 'gesture', 'environment', 'pose', 'presence', 'emotion', 'ocr'
    """
    try:
        duration = int(scan_time)
    except:
        duration = 5

    task_type = str(task_type).lower().strip()
    cap = cv2.VideoCapture(0)
    
    # 5G Resolution Settings
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 60)

    if not cap.isOpened():
        return "❌ Vision Error: Webcam could not be initialized."

    # MediaPipe Initializations
    mp_hands = mp.solutions.hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
    mp_pose = mp.solutions.pose.Pose(min_detection_confidence=0.7)
    mp_draw = mp.solutions.drawing_utils

    # State Variables
    is_dragging = False
    plocX, plocY = 0, 0
    p_scroll_y = 0
    p_zoom_dist = 0
    screen_w, screen_h = 1920, 1080 # Update to your monitor resolution
    frameR = 50 # Boundary padding
    found_objects = set()
    
    print(f"👁️ [Myra Vision] Mode: {task_type.upper()} | Time: {duration}s")
    
    # Infinite loop for Gesture mode, timed loop for others
    end_time = time.time() + (999999 if task_type == "gesture" else duration)

    while time.time() < end_time:
        success, img = cap.read()
        if not success: break
        
        img = cv2.flip(img, 1)
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        # --- MODE 1: 5G GESTURE CONTROL ---
        if task_type == "gesture":
            results = mp_hands.process(rgb_img)
            cv2.rectangle(img, (frameR, frameR), (640-frameR, 480-frameR), (0, 255, 0), 2)
            
            if results.multi_hand_landmarks:
                for hand_lms in results.multi_hand_landmarks:
                    mp_draw.draw_landmarks(img, hand_lms, mp.solutions.hands.HAND_CONNECTIONS)
                    lm = hand_lms.landmark
                    
                    # Target points: 8=Index, 4=Thumb, 12=Middle, 20=Pinky
                    x8, y8 = int(lm[8].x * 640), int(lm[8].y * 480)
                    
                    # 5G Mouse Motion
                    mx = np.interp(x8, (frameR, 640-frameR), (0, screen_w))
                    my = np.interp(y8, (frameR, 480-frameR), (0, screen_h))
                    mouse.position = (mx, my)

                    # Contact Click (Thumb & Index)
                    dist_click = math.hypot(lm[8].x - lm[4].x, lm[8].y - lm[4].y)
                    if dist_click < 0.025:
                        if not is_dragging:
                            mouse.press(Button.left)
                            is_dragging = True
                    else:
                        if is_dragging:
                            mouse.release(Button.left)
                            is_dragging = False

                    # Vertical Scroll (Index & Middle)
                    dist_scroll = math.hypot(lm[8].x - lm[12].x, lm[8].y - lm[12].y)
                    if dist_scroll < 0.03:
                        if p_scroll_y != 0:
                            mouse.scroll(0, (p_scroll_y - y8) / 5)
                        p_scroll_y = y8
                    else: p_scroll_y = 0

            cv2.imshow("Myra 5G Gesture Engine", img)

        # --- MODE 2: ENVIRONMENT ANALYSIS (YOLO) ---
        elif task_type == "environment":
            results = model(img, stream=True, conf=0.5, verbose=False)
            for r in results:
                for box in r.boxes:
                    name = model.names[int(box.cls[0])]
                    found_objects.add(name)
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    cv2.rectangle(img, (x1, y1), (x2, y2), (255, 0, 0), 2)
                    cv2.putText(img, name, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
            
            cv2.imshow("Myra Scout Mode (YOLOv8)", img)

        # --- MODE 3: FULL BODY POSE ---
        elif task_type == "pose":
            results = mp_pose.process(rgb_img)
            if results.pose_landmarks:
                mp_draw.draw_landmarks(img, results.pose_landmarks, mp.solutions.pose.POSE_CONNECTIONS)
            cv2.imshow("Myra Body Tracking", img)

        # Global Escape
        if cv2.waitKey(1) & 0xFF == ord('q') or keyboard.is_pressed('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    
    # Return specific summaries to the AI Brain
    if task_type == "environment":
        return f"Environment Analysis Complete. Objects detected: {', '.join(found_objects) if found_objects else 'None'}."
    return f"Vision task '{task_type}' finished."