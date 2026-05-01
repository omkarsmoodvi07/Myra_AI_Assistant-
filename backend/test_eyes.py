import cv2
import mediapipe as mp

print("Starting Camera Diagnostic...")

# Initialize the Neural Network
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

# Try to open Camera 0 (the default webcam)
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("❌ Error: Cannot access Camera 0. Try changing '0' to '1' in the code.")
    exit()

print("✅ Camera active. Press 'q' on your keyboard to close the window.")

while True:
    success, img = cap.read()
    if not success:
        print("Failed to grab frame.")
        break
        
    # Flip the image so it acts like a mirror
    img = cv2.flip(img, 1)
    
    # MediaPipe needs RGB colors to process
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)
    
    # If the AI detects a hand, draw the skeleton!
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
    # Show the window to the user
    cv2.imshow("Myra's Eyes - Diagnostic View", img)
    
    # Break loop if 'q' is pressed
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()