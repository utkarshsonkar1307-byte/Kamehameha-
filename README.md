# 🌌 Real-Time Anime VFX Engine: Kamehameha AR v3.0

An advanced Computer Vision engine built using Python, OpenCV, and MediaPipe to track side-profile user postures and deploy responsive, high-density plasma energy beams in real time.

## 📺 Project Demo
<video src="demo.mp4" width="100%" controls autoplay loop muted></video>

---

## 🔗 Quick Navigation
* [Key Features](#-key-features)
* [System Architecture](#-system-architecture)
* [Deep-Dive Engineering & Math](#-deep-dive-engineering--math)
* [Code Pipeline](#-code-pipeline)
* [Dependencies & Setup](#-dependencies--setup)
* [Troubleshooting](#-troubleshooting)

---

## 🚀 Key Features
* Occlusion Fallback: Replaces blinded wrist tracking with custom predictive elbow-vector calculations during hand-cupping states.
* Profile Optimization: Implements a dynamic forward offset matrix to lock visual anchors within side-profile palm coordinates.
* Additive Compositing: Uses multi-layered Gaussian blurs and matrix addition to generate authentic light-bloom textures.
* Physics State Engine: Restricts execution using a calculus-based velocity check to suppress accidental triggers.

---

## 🎮 System Architecture

[ STATE 0: IDLE ] --( Hands cup near hip: Wrists Delta < 0.08 )--> [ STATE 1: CHARGING ] --( Velocity Spike: x Delta > 0.15 )--> [ STATE 2: FIRING ]

* IDLE: Monitors webcam stream matrix; buffers coordinate history. Audio channel clear.
* CHARGING: Triggers loop on kame_charge.mp3. Renders and scales ki_ball.png centered between hand tracking nodes.
* FIRING: Terminates charge audio; fires kame_fire.mp3. Renders full alpha-blended plasma rail overlay across the screen.

---

## 🛠️ Deep-Dive Engineering & Math

1. Joint Vector Occlusion Solution
When hand landmarks overlap and drop below a confidence score of 0.6 due to hand-cupping, the system initiates a geometric tracking fallback. Forearm directional vectors are calculated from the stable shoulder and elbow joint nodes to continuously calculate the hidden palm center.

2. Calculus-Based Velocity Thresholding
To isolate intentional forward thrust movements from casual postural changes, the system monitors frame-to-frame velocity metrics. State execution transitions to FIRING only when the velocity vector sustains an explosive acceleration spike across 3 consecutive frames.

3. Alpha Mask Additive Blending
The application applies a localized Gaussian Blur to the asset boundary arrays to isolate the core energy mask. This blurred layer is injected into the live camera stream frame using OpenCV's native additive matrix operations (cv2.add) to force the bright center core to saturation points while melting the edges softly into the ambient light.

---

## 📦 Code Pipeline

1. Acquisition: Captures frame matrix via cv2.VideoCapture(0), flips horizontally, and normalizes from BGR to RGB space.
2. Mesh Extraction: Pushes frame to mp_pose.Pose.process() thread to map 33 distinct 3D landmarks (x, y, z).
3. Matrix Check: Computes spatial distance matrix between indices 15/16 (Wrists) and 23/24 (Hips) to evaluate state transitions.
4. Compositing: Fires audio tracks via pygame.mixer, applies local Gaussian blurs to image assets, and outputs raw pixels via cv2.imshow().

---

## ⚙️ Dependencies & Setup

Prerequisites: Python 3.10+ and an active webcam.

Installation & Run Commands:
git clone https://github.com/utkarshsonkar1307-byte/Kamehameha.git
cd Kamehameha
pip install -r requirements.txt
python main.py

---

## 🔍 Troubleshooting

* Tracking Flickers: Low ambient environment contrast. Increase lighting or apply cv2.convertScaleAbs to boost brightness.
* Early Firing: Low motion velocity threshold. Incrementally increase the internal script variable VELOCITY_THRESHOLD.
* Asset Drift: Full side-profile blocks tracking arm. Position webcam at a 45-degree angle to keep both elbow vectors visible.

***

Developed with pc by Utkarsh Sonkar. If you found this implementation interesting, feel free to drop a star on this repository!
