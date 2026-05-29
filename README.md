# 🖱️ Virtual Mouse Controller

Control your mouse cursor using hand gestures — no physical mouse needed! This project uses your webcam, MediaPipe for real-time hand tracking, and PyAutoGUI to translate finger movements into mouse actions.

---

## 📋 Table of Contents

- [Features](#features)
- [How It Works](#how-it-works)
- [Gesture Controls](#gesture-controls)
- [Requirements](#requirements)
- [Installation](#installation)
- [Running the App](#running-the-app)
- [Module Overview](#module-overview)
- [Configuration & Tuning](#configuration--tuning)
- [Troubleshooting](#troubleshooting)
- [Platform Notes](#platform-notes)

---

## ✨ Features

- Real-time hand tracking via webcam
- Smooth cursor movement with configurable smoothing
- Left-click via index finger + thumb pinch
- Right-click via middle finger + thumb pinch
- Live on-screen HUD showing status, distance, and screen coordinates
- Mirror mode for intuitive control
- Auto-downloads the MediaPipe hand landmark model on first run
- Safe cursor clamping — cursor never reaches screen corners

---

## ⚙️ How It Works

1. The webcam feed is captured using **OpenCV**.
2. Each frame is sent to **MediaPipe HandLandmarker** (Tasks API), which detects 21 hand landmarks.
3. The positions of the index finger tip, thumb tip, and middle finger tip are extracted.
4. The index finger position is mapped from the webcam frame to screen coordinates, and the cursor is moved using **PyAutoGUI**.
5. Pinch gestures (fingertip distance below a threshold) trigger mouse clicks.
6. A smoothing algorithm prevents jitter by interpolating between the previous and current cursor positions.
7. Cursor coordinates are clamped to a safe zone to prevent PyAutoGUI's failsafe from triggering.

---

## 🖐️ Gesture Controls

| Gesture | Action |
|--------|--------|
| Move **index finger** | Move the cursor |
| **Index finger + Thumb** close together | Left click |
| **Middle finger + Thumb** close together | Right click |
| Press **`q`** on keyboard | Quit the program |

> **Tip:** Move your hand within the green rectangle drawn on screen — this is the active tracking area.

---

## 📦 Requirements

### Python Version

- **Python 3.10** recommended
- Python 3.10–3.12 supported
- Python 3.8–3.9 will **not** work — MediaPipe 0.10.30+ requires Python 3.10+

### Python Packages

| Package | Version | Purpose |
|---------|---------|---------|
| `mediapipe` | ≥ 0.10.30 | Hand landmark detection (Tasks API) |
| `opencv-python` | ≥ 4.8.0 | Webcam capture & frame rendering |
| `pyautogui` | ≥ 0.9.54 | Mouse movement & click simulation |
| `numpy` | ≥ 1.24.0 | Coordinate math & interpolation |

> `math`, `time`, `os`, and `urllib` are part of Python's standard library — no installation needed.

### Model File (Auto-Downloaded)

On first run, `VMSE.py` automatically downloads:
- **File:** `hand_landmarker.task` (~8MB)
- **Source:** Google MediaPipe model repository
- Saved in the same folder as `VMSE.py`
- Internet connection required only for the first run

### Hardware

- A working **webcam** (built-in or USB)
- Recommended: at least **2 CPU cores** for smooth real-time processing

---

## 🛠️ Installation

### Step 1 — Clone or download the project

```bash
git clone https://github.com/your-username/virtual-mouse.git
cd virtual-mouse
```

Or simply place `VMSE.py` and `requirements.txt` in the same folder.

### Step 2 — Create a virtual environment (recommended)

```bash
python -m venv .venv
```

Activate it:

- **Windows (Command Prompt):**
  ```bash
  .venv\Scripts\activate
  ```
- **Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

> **VS Code tip:** Press `Ctrl+Shift+P` → **Python: Select Interpreter** → choose the `.venv` entry. VS Code will then auto-activate it in every new terminal.

> **PowerShell tip:** If you get a *"running scripts is disabled"* error, run this once:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### Step 3 — Install dependencies

Always use `python -m pip` to avoid path mismatch errors with the launcher:

```bash
python -m pip install -r requirements.txt
```

> **Tip:** If pip notifies you of an update, upgrade it with:
> ```bash
> python -m pip install --upgrade pip
> ```

### Linux-only: install system packages

```bash
sudo apt-get update
sudo apt-get install python3-tk python3-dev scrot python3-xlib
```

---

## ▶️ Running the App

```bash
python VMSE.py
```

**First run:** The app will download the hand landmark model (~8MB) automatically — wait a moment, then the webcam window will open.

**Subsequent runs:** Launches immediately since the model is already saved locally.

To quit, press **`q`** in the webcam window or use **Ctrl+C** in the terminal.

---

## 🔬 Module Overview

### `VirtualMouse` class

| Method | Description |
|--------|-------------|
| `__init__()` | Downloads model, sets up MediaPipe HandLandmarker (Tasks API), screen dimensions, smoothing, and click parameters |
| `calculate_distance(p1, p2)` | Returns Euclidean distance between two (x, y) points using `math.hypot` |
| `get_finger_positions(landmarks, shape)` | Extracts pixel coordinates of index tip (landmark 8), thumb tip (landmark 4), and middle tip (landmark 12) |
| `move_mouse(x, y)` | Maps frame coordinates to screen coordinates via `np.interp`, applies smoothing, clamps to safe zone, then calls `pyautogui.moveTo()` |
| `detect_click(fingers)` | Checks if index + thumb distance is below threshold; returns click flag and distance |
| `detect_right_click(fingers)` | Same as above but for middle + thumb; triggers right click |
| `draw_landmarks_manual(frame, landmarks)` | Draws all 21 hand landmarks and connections using OpenCV directly |
| `draw_ui(frame, ...)` | Overlays tracking dots, connecting lines, status text, and instructions on the frame |
| `run()` | Main loop: reads frames, runs MediaPipe, handles gestures, displays the window |

### `download_model()` function

Checks if `hand_landmarker.task` exists locally — downloads it from Google's MediaPipe model repo if not. Called automatically on startup.

### Hand Landmarks Used

```
Landmark 4  → Thumb tip
Landmark 8  → Index finger tip    ← primary cursor control
Landmark 12 → Middle finger tip
```

### MediaPipe API Used

This project uses the **MediaPipe Tasks API** (`mediapipe.tasks.python.vision.HandLandmarker`), which replaced the old `mp.solutions.hands` API in MediaPipe 0.10.x. The Tasks API requires a `.task` model file and uses `detect_for_video()` instead of `process()`.

---

## 🎛️ Configuration & Tuning

All key parameters are in `__init__()` in `VMSE.py`:

| Parameter | Default | What it does |
|-----------|---------|--------------|
| `smoothing` | `5` | Higher = smoother but slower cursor. Lower = more responsive but jittery |
| `click_threshold` | `40` | Max pixel distance between fingertips to register a click. Increase if clicks are hard to trigger |
| `click_cooldown` | `0.5` | Seconds between consecutive clicks. Prevents accidental double-clicks |
| `safe_margin` | `10` | Pixels from screen edge the cursor will never cross. Prevents failsafe trigger |
| `min_hand_detection_confidence` | `0.7` | MediaPipe detection sensitivity (0.0–1.0) |
| `min_tracking_confidence` | `0.7` | MediaPipe tracking sensitivity (0.0–1.0) |

---

## 🐛 Troubleshooting

**`module 'mediapipe' has no attribute 'solutions'`**
- Your MediaPipe version is 0.10.30+ which removed the old API
- Use the updated `VMSE.py` which uses the new Tasks API (`mediapipe.tasks.python.vision`)

**`module 'mediapipe.tasks.python.vision' has no attribute 'drawing_utils'`**
- Remove these two lines from `__init__()` if present — they are not needed:
  ```python
  self.mp_drawing = vision.drawing_utils
  self.mp_hands_connections = vision.HandLandmarksConnections.HAND_CONNECTIONS
  ```
- Landmarks are drawn manually using OpenCV in `draw_landmarks_manual()`

**PyAutoGUI failsafe triggered (cursor flew to screen corner)**
- This is fixed in the current version via safe margin clamping in `move_mouse()`
- Keep your hand within the green rectangle on screen for best results

**`Fatal error in launcher: Unable to create process`**
- Your venv path has a mismatch. Use `python -m pip` instead of `pip` directly:
  ```bash
  python -m pip install -r requirements.txt
  ```

**Webcam not opening**
- Ensure no other app is using the webcam
- Try changing `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)` for a second camera

**Clicks not registering**
- Bring fingertips closer together
- Increase `click_threshold` (e.g. to `55` or `60`)

**Laggy or choppy tracking**
- Lower the MediaPipe confidence values slightly (e.g. `0.5`)
- Reduce `smoothing` to `3`
- Ensure good, consistent lighting on your hand

**`ImportError` or `ModuleNotFoundError`**
- Double-check your virtual environment is activated
- Re-run `python -m pip install -r requirements.txt`

---

## 💻 Platform Notes

### macOS
Grant Accessibility permissions to your terminal or IDE:
> **System Settings → Privacy & Security → Accessibility** → enable your terminal app

### Linux (X11)
Install system dependencies before pip packages:
```bash
sudo apt-get install python3-tk python3-dev scrot python3-xlib
```
Wayland display servers may have limited PyAutoGUI support — use X11 session if possible.

### Windows
No additional system setup required. Run from Command Prompt or PowerShell with the virtual environment activated.
If PowerShell blocks script execution, run once:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## 📄 License

This project is provided for educational and personal use.
