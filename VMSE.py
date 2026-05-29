"""
Virtual Mouse Controller using Hand Gestures
Uses MediaPipe Tasks API (0.10.30+) for hand tracking and OpenCV for video capture
Control your mouse cursor with hand movements!
"""

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
import pyautogui
import numpy as np
import time
import urllib.request
import os
from math import hypot


def download_model(model_path="hand_landmarker.task"):
    """Download the MediaPipe hand landmarker model if not present"""
    if not os.path.exists(model_path):
        print("Downloading hand landmark model (~8MB)... please wait.")
        url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
        urllib.request.urlretrieve(url, model_path)
        print("Model downloaded successfully!")
    return model_path


class VirtualMouse:
    def __init__(self):
        # Download and load model
        model_path = download_model()

        # Initialize MediaPipe Hand Landmarker (new Tasks API)
        base_options = mp_python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.7,
            min_hand_presence_confidence=0.7,
            min_tracking_confidence=0.7,
        )
        self.landmarker = vision.HandLandmarker.create_from_options(options)

        # Get screen dimensions
        self.screen_width, self.screen_height = pyautogui.size()

        # Webcam frame dimensions
        self.frame_width = 640
        self.frame_height = 480

        # Smoothing parameters
        self.prev_x, self.prev_y = 0, 0
        self.smoothing = 5

        # Click detection parameters
        self.click_threshold = 40
        self.last_click_time = 0
        self.click_cooldown = 0.5  # seconds

        # Control flags
        self.is_running = True

        # PyAutoGUI settings
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.01

    def calculate_distance(self, point1, point2):
        """Calculate Euclidean distance between two points"""
        return hypot(point2[0] - point1[0], point2[1] - point1[1])

    def get_finger_positions(self, hand_landmarks, frame_shape):
        """Extract key finger tip positions from NormalizedLandmark list"""
        h, w = frame_shape[:2]

        # Index finger tip (landmark 8)
        index_tip = hand_landmarks[8]
        index_x = int(index_tip.x * w)
        index_y = int(index_tip.y * h)

        # Thumb tip (landmark 4)
        thumb_tip = hand_landmarks[4]
        thumb_x = int(thumb_tip.x * w)
        thumb_y = int(thumb_tip.y * h)

        # Middle finger tip (landmark 12)
        middle_tip = hand_landmarks[12]
        middle_x = int(middle_tip.x * w)
        middle_y = int(middle_tip.y * h)

        return {
            "index": (index_x, index_y),
            "thumb": (thumb_x, thumb_y),
            "middle": (middle_x, middle_y),
        }

    def move_mouse(self, x, y):
        """Move mouse with smoothing"""
        screen_x = np.interp(x, [100, self.frame_width - 100], [0, self.screen_width])
        screen_y = np.interp(y, [100, self.frame_height - 100], [0, self.screen_height])

        smooth_x = self.prev_x + (screen_x - self.prev_x) / self.smoothing
        smooth_y = self.prev_y + (screen_y - self.prev_y) / self.smoothing

        # Clamp to safe zone — keeps cursor 10px away from all edges
        # This prevents PyAutoGUI failsafe from triggering at screen corners
        safe_margin = 10
        smooth_x = max(safe_margin, min(self.screen_width - safe_margin, smooth_x))
        smooth_y = max(safe_margin, min(self.screen_height - safe_margin, smooth_y))

        pyautogui.moveTo(smooth_x, smooth_y)
        self.prev_x, self.prev_y = smooth_x, smooth_y

        return int(smooth_x), int(smooth_y)

    def detect_click(self, fingers):
        """Detect left click gesture (index finger and thumb close together)"""
        distance = self.calculate_distance(fingers["index"], fingers["thumb"])
        current_time = time.time()

        if distance < self.click_threshold:
            if current_time - self.last_click_time > self.click_cooldown:
                self.last_click_time = current_time
                return True, distance

        return False, distance

    def detect_right_click(self, fingers):
        """Detect right click gesture (middle finger and thumb close together)"""
        distance = self.calculate_distance(fingers["middle"], fingers["thumb"])
        current_time = time.time()

        if distance < self.click_threshold:
            if current_time - self.last_click_time > self.click_cooldown:
                self.last_click_time = current_time
                return True, distance

        return False, distance

    def draw_landmarks_manual(self, frame, hand_landmarks):
        """Draw hand landmarks manually using OpenCV"""
        h, w = frame.shape[:2]
        connections = [
            (0,1),(1,2),(2,3),(3,4),       # Thumb
            (0,5),(5,6),(6,7),(7,8),        # Index
            (0,9),(9,10),(10,11),(11,12),   # Middle
            (0,13),(13,14),(14,15),(15,16), # Ring
            (0,17),(17,18),(18,19),(19,20), # Pinky
            (5,9),(9,13),(13,17)            # Palm
        ]
        points = []
        for lm in hand_landmarks:
            points.append((int(lm.x * w), int(lm.y * h)))

        for start, end in connections:
            cv2.line(frame, points[start], points[end], (0, 200, 0), 2)

        for pt in points:
            cv2.circle(frame, pt, 4, (255, 255, 255), -1)

    def draw_ui(self, frame, fingers, click_distance, is_clicking, screen_pos):
        """Draw UI elements on frame"""
        h, w, _ = frame.shape

        # Draw active area border
        cv2.rectangle(frame, (100, 100), (w - 100, h - 100), (0, 255, 0), 2)

        # Draw finger tip circles
        cv2.circle(frame, fingers["index"], 10, (255, 0, 255), -1)
        cv2.circle(frame, fingers["thumb"], 10, (255, 0, 0), -1)
        cv2.circle(frame, fingers["middle"], 10, (0, 255, 255), -1)

        # Draw line between index and thumb
        cv2.line(frame, fingers["index"], fingers["thumb"], (0, 255, 0), 2)

        # Status text
        status_color = (0, 0, 255) if is_clicking else (0, 255, 0)
        status_text = "CLICKING!" if is_clicking else "Tracking"
        cv2.putText(frame, status_text, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)

        cv2.putText(frame, f"Distance: {int(click_distance)}", (20, 90),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        cv2.putText(frame, f"Screen Pos: ({screen_pos[0]}, {screen_pos[1]})", (20, 120),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        # Instructions
        instructions = [
            "Index finger: Move cursor",
            "Index + Thumb close: Left click",
            "Middle + Thumb close: Right click",
            "Press 'q' to quit",
        ]
        y_offset = h - 120
        for i, instruction in enumerate(instructions):
            cv2.putText(frame, instruction, (20, y_offset + i * 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        return frame

    def run(self):
        """Main loop for virtual mouse"""
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.frame_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.frame_height)

        if not cap.isOpened():
            print("Error: Cannot access webcam!")
            return

        print("Virtual Mouse Started!")
        print("=" * 50)
        print("Controls:")
        print("- Move your INDEX FINGER to control the cursor")
        print("- Bring INDEX finger and THUMB together to LEFT CLICK")
        print("- Bring MIDDLE finger and THUMB together to RIGHT CLICK")
        print("- Press 'q' to quit")
        print("=" * 50)

        frame_timestamp = 0

        while self.is_running:
            success, frame = cap.read()
            if not success:
                print("Error: Cannot read from webcam!")
                break

            # Flip frame for mirror effect
            frame = cv2.flip(frame, 1)

            # Convert BGR to RGB for MediaPipe
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Create MediaPipe Image
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

            # Run detection (VIDEO mode needs timestamp in milliseconds)
            frame_timestamp += 1
            results = self.landmarker.detect_for_video(mp_image, frame_timestamp)

            click_distance = 0
            is_clicking = False
            screen_pos = (0, 0)

            if results.hand_landmarks:
                for hand_landmarks in results.hand_landmarks:
                    # Draw landmarks
                    self.draw_landmarks_manual(frame, hand_landmarks)

                    # Get finger positions
                    fingers = self.get_finger_positions(hand_landmarks, frame.shape)

                    # Move mouse
                    screen_pos = self.move_mouse(fingers["index"][0], fingers["index"][1])

                    # Detect left click
                    left_click, click_distance = self.detect_click(fingers)
                    if left_click:
                        pyautogui.click()
                        is_clicking = True
                        print("LEFT CLICK!")

                    # Detect right click
                    right_click, _ = self.detect_right_click(fingers)
                    if right_click:
                        pyautogui.rightClick()
                        is_clicking = True
                        print("RIGHT CLICK!")

                    # Draw UI
                    frame = self.draw_ui(frame, fingers, click_distance, is_clicking, screen_pos)

            else:
                cv2.putText(frame, "No hand detected", (20, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

            cv2.imshow("Virtual Mouse Controller", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                self.is_running = False

        cap.release()
        cv2.destroyAllWindows()
        self.landmarker.close()
        print("\nVirtual Mouse Stopped!")


def main():
    """Entry point"""
    try:
        print("\n" + "=" * 50)
        print(" " * 10 + "VIRTUAL MOUSE CONTROLLER")
        print("=" * 50 + "\n")

        mouse = VirtualMouse()
        mouse.run()

    except KeyboardInterrupt:
        print("\n\nProgram interrupted by user")
    except Exception as e:
        print(f"\nError: {e}")
        print("Make sure you have installed all required packages!")


if __name__ == "__main__":
    main()
