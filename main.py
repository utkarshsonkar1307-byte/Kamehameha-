import cv2
import mediapipe as mp
import numpy as np
import pygame
import time
import math
import random
import sys

# ─── INITIALIZATION LOGS ──────────────────────────────────────────────────────
print("[System] Initializing Ultimate Kamehameha Engine v3.0 (Final Cut)...")

try:
    pygame.mixer.init()
except Exception:
    pass

def load_sound(filename):
    try:
        return pygame.mixer.Sound(filename)
    except Exception:
        return None

charge_sound = load_sound("kame_charge.mp3")
fire_sound = load_sound("kame_fire.mp3")

mp_pose = mp.solutions.pose
pose = mp_pose.Pose(
    static_image_mode=False,
    model_complexity=1, 
    smooth_landmarks=True,
    min_detection_confidence=0.5, 
    min_tracking_confidence=0.5
)

# ─── TUNING PARAMETERS (SIDE-PROFILE OPTIMIZED) ───────────────────────────────
CHARGE_TIME = 0.85       # Instant response matching your athletic speed
GRACE_PERIOD = 0.6       
WRIST_DIST_THRESH = 0.25 
BEAM_DURATION = 2.0

STATE_IDLE = "IDLE"
STATE_CHARGING = "CHARGING"
STATE_RELEASE = "RELEASE"

state = STATE_IDLE
charge_start = 0.0
beam_origin = (0, 0)
beam_direction = 1       
beam_start_t = 0.0
lost_pose_time = 0.0
fire_sound_played = False
last_known_mid = None

prev_mid = None
last_time = time.time()

# ─── VISUAL EFFECT CORES ──────────────────────────────────────────────────────
class LightningSpark:
    def __init__(self, cx, cy, radius):
        self.points = []
        segments = 4
        cur_x, cur_y = cx, cy
        for _ in range(segments):
            angle = random.uniform(0, 2 * math.pi)
            length = random.uniform(5, radius * 0.7)
            cur_x += int(math.cos(angle) * length)
            cur_y += int(math.sin(angle) * length)
            self.points.append((cur_x, cur_y))
        self.color = random.choice([(255, 245, 200), (255, 200, 100)])
        self.life = random.uniform(0.1, 0.25)
        self.born = time.time()

    def is_alive(self):
        return (time.time() - self.born) < self.life

    def render(self, frame):
        if len(self.points) < 2: return
        for i in range(len(self.points) - 1):
            cv2.line(frame, self.points[i], self.points[i+1], self.color, 2, cv2.LINE_AA)

class CinematicParticle:
    def __init__(self, cx, cy, charge_frac):
        angle = random.uniform(0, 2 * math.pi)
        dist = random.uniform(50, 150 * (1.1 - charge_frac))
        self.x = float(cx) + math.cos(angle) * dist
        self.y = float(cy) + math.sin(angle) * dist
        self.vx = -math.cos(angle) * random.uniform(4, 9 + charge_frac * 6)
        self.vy = -math.sin(angle) * random.uniform(4, 9 + charge_frac * 6)
        self.life = random.uniform(0.3, 0.6)
        self.born = time.time()
        self.max_r = random.randint(3, 8)
        self.color = (255, 230, 130) if random.random() > 0.3 else (255, 255, 255)

    def is_alive(self):
        return (time.time() - self.born) < self.life

    def update_and_render(self, frame):
        dt = time.time() - self.born
        alpha = max(0.0, 1.0 - dt / self.life)
        self.x += self.vx
        self.y += self.vy
        cx, cy = int(self.x), int(self.y)
        h, w = frame.shape[:2]
        if 0 < cx < w and 0 < cy < h:
            radius = max(1, int(self.max_r * alpha))
            mask = np.zeros_like(frame)
            cv2.circle(mask, (cx, cy), radius, self.color, -1)
            cv2.circle(mask, (cx, cy), radius * 2, (255, 120, 30), -1)
            cv2.GaussianBlur(mask, (5, 5), 0, dst=mask)
            cv2.add(frame, mask, dst=frame)

particles = []
sparks = []

def analyze_pose(lm, w, h):
    global last_known_mid
    lw, rw = lm[mp_pose.PoseLandmark.LEFT_WRIST], lm[mp_pose.PoseLandmark.RIGHT_WRIST]
    le, re = lm[mp_pose.PoseLandmark.LEFT_ELBOW], lm[mp_pose.PoseLandmark.RIGHT_ELBOW]
    
    wrists_visible = lw.visibility > 0.5 and rw.visibility > 0.5
    lx, ly = int(lw.x * w), int(lw.y * h)
    rx, ry = int(rw.x * w), int(rw.y * h)
    lex, ley = int(le.x * w), int(le.y * h)
    rex, rey = int(re.x * w), int(re.y * h)
    
    if wrists_visible:
        dist = np.hypot(lx - rx, ly - ry)
        mid = ((lx + rx) // 2, (ly + ry) // 2)
        last_known_mid = mid
    else:
        dist = np.hypot(lex - rex, ley - rey) * 0.65
        mid = last_known_mid if last_known_mid is not None else ((lex + rex) // 2, (ley + rey) // 2)
            
    direction = 1 if (lx + rx) / 2 > (lex + rex) / 2 else -1
    is_valid = dist < (w * WRIST_DIST_THRESH)
    return is_valid, mid, direction

def draw_aura(frame, lm, w, h, charge_frac):
    nodes = [mp_pose.PoseLandmark.LEFT_SHOULDER, mp_pose.PoseLandmark.RIGHT_SHOULDER, mp_pose.PoseLandmark.NOSE]
    pulse = 0.6 + 0.4 * math.sin(time.time() * 12)
    intensity = (0.05 + charge_frac * 0.22) * pulse
    for node in nodes:
        if lm[node].visibility > 0.5:
            px, py = int(lm[node].x * w), int(lm[node].y * h)
            overlay = frame.copy()
            cv2.circle(overlay, (px, py), int(45 * pulse), (255, 190, 60), -1)
            cv2.addWeighted(overlay, intensity, frame, 1.0 - intensity, 0, frame)

def draw_cinematic_orb(frame, center, radius):
    h, w = frame.shape[:2]
    cx, cy = center
    r_ext = radius * 3
    x1, y1 = max(0, cx - r_ext), max(0, cy - r_ext)
    x2, y2 = min(w, cx + r_ext), min(h, cy + r_ext)
    if (x2 - x1) <= 0 or (y2 - y1) <= 0: return
    effect_layer = np.zeros_like(frame[y1:y2, x1:x2])
    ccx, ccy = cx - x1, cy - y1
    cv2.circle(effect_layer, (ccx, ccy), int(radius * 2.8), (30, 80, 255), -1)
    effect_layer = cv2.GaussianBlur(effect_layer, (53, 53), 0)
    cv2.circle(effect_layer, (ccx, ccy), int(radius * 1.3), (255, 210, 100), -1)
    effect_layer = cv2.GaussianBlur(effect_layer, (25, 25), 0)
    cv2.circle(effect_layer, (ccx, ccy), int(radius * 0.6), (255, 255, 255), -1)
    cv2.add(frame[y1:y2, x1:x2], effect_layer, dst=frame[y1:y2, x1:x2])

def draw_plasma_beam(frame, origin, direction, progress, now):
    ox, oy = origin
    fh, fw = frame.shape[:2]
    target_x = fw if direction == 1 else 0
    total_travel = abs(target_x - ox)
    current_length = total_travel * min(progress * 2.5, 1.0)
    if current_length <= 0: return
    end_x = int(ox + (direction * current_length))
    end_x = max(0, min(end_x, fw))
    max_h = int(fh * 0.28) 
    base_h = 24           
    beam_mask = np.zeros_like(frame)
    h_outer = int(base_h + max_h * 1.3 * (abs(end_x - ox) / fw))
    pts_outer = np.array([[ox, oy - base_h], [end_x, oy - h_outer], [end_x, oy + h_outer], [ox, oy + base_h]], np.int32)
    cv2.fillPoly(beam_mask, [pts_outer], (255, 95, 10))
    beam_mask = cv2.GaussianBlur(beam_mask, (55, 55), 0)
    h_mid = int(base_h + max_h * 0.8 * (abs(end_x - ox) / fw))
    pts_mid = np.array([[ox, oy - base_h], [end_x, oy - h_mid], [end_x, oy + h_mid], [ox, oy + base_h]], np.int32)
    cv2.fillPoly(beam_mask, [pts_mid], (255, 200, 60))
    beam_mask = cv2.GaussianBlur(beam_mask, (19, 19), 0)
    cv2.add(frame, beam_mask, dst=frame)
    h_core = int(base_h + max_h * 0.35 * (abs(end_x - ox) / fw))
    pts_core = np.array([[ox, oy - 8], [end_x, oy - h_core], [end_x, oy + h_core], [ox, oy + 8]], np.int32)
    cv2.fillPoly(frame, [pts_core], (255, 255, 255))

    step = 24 if direction == 1 else -24
    wave_mask = np.zeros_like(frame)
    for orientation in [-1, 1]:
        wave_pts = []
        for x in range(ox, end_x, step):
            t_frac = abs(x - ox) / max(current_length, 1)
            h_local = base_h + (max_h * 0.78) * t_frac
            wave_oscillation = 3 * math.sin(x * 0.09 - now * 50) + (random.uniform(-1, 1))
            y = int(oy + orientation * (h_local + wave_oscillation))
            wave_pts.append([x, y])
        if len(wave_pts) > 1:
            cv2.polylines(wave_mask, [np.array(wave_pts, np.int32)], False, (255, 255, 235), 2, cv2.LINE_AA)
    cv2.GaussianBlur(wave_mask, (3, 3), 0, dst=wave_mask)
    cv2.add(frame, wave_mask, dst=frame)

    burst_mask = np.zeros_like(frame)
    pulse_r = int(85 * (1.0 + 0.04 * math.sin(now * 60)))
    cv2.circle(burst_mask, (ox, oy), int(pulse_r * 1.4), (255, 130, 30), -1)
    cv2.circle(burst_mask, (ox, oy), pulse_r, (255, 255, 255), -1)
    cv2.GaussianBlur(burst_mask, (25, 25), 0, dst=burst_mask)
    cv2.add(frame, burst_mask, dst=frame)

def apply_camera_shake(frame, intensity):
    if intensity <= 0: return frame
    dx, dy = random.randint(-intensity, intensity), random.randint(-intensity, intensity)
    matrix = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(frame, matrix, (frame.shape[1], frame.shape[0]))

# ─── HARDWARE ACQUISITION ─────────────────────────────────────────────────────
cap = None
for index in [0, 1, 2, -1]:
    cap = cv2.VideoCapture(index)
    if cap.isOpened(): break
if cap is None or not cap.isOpened(): sys.exit()

mid_point = (0, 0)

# ─── MAIN PROGRAM LOOP ────────────────────────────────────────────────────────
while True:
    success, frame = cap.read()
    if not success: continue

    frame = cv2.flip(frame, 1)
    h, w = frame.shape[:2]
    rgb_converted = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = pose.process(rgb_converted)
    
    current_time = time.time()
    dt = max(0.001, current_time - last_time)
    last_time = current_time

    pose_detected = False
    current_mid = None
    inferred_direction = 1

    if results.pose_landmarks:
        pose_detected, current_mid, inferred_direction = analyze_pose(results.pose_landmarks.landmark, w, h)
        
        if pose_detected:
            lost_pose_time = 0.0
        else:
            if lost_pose_time == 0.0: lost_pose_time = current_time
        
        pose_active = pose_detected or (lost_pose_time > 0 and (current_time - lost_pose_time) < GRACE_PERIOD)

        velocity = 0.0
        if current_mid and prev_mid:
            pix_dist = np.hypot(current_mid[0] - prev_mid[0], current_mid[1] - prev_mid[1])
            velocity = pix_dist / dt
        if current_mid:
            prev_mid = current_mid

        # ── SYSTEM STATE MACHINE ──
        if state == STATE_IDLE:
            if pose_detected:
                state = STATE_CHARGING
                charge_start = current_time
                fire_sound_played = False
                if charge_sound: charge_sound.play(-1)

        elif state == STATE_CHARGING:
            elapsed = current_time - charge_start
            charge_frac = min(elapsed / CHARGE_TIME, 1.0)
            
            # PROFILE FIX: Apply positional offsets down and out during the load charge
            if current_mid: 
                mid_point = (current_mid[0] + (inferred_direction * 25), current_mid[1] + 35)
            
            if random.random() < 0.75:
                particles.append(CinematicParticle(mid_point[0], mid_point[1], charge_frac))
            if random.random() < 0.3:
                sparks.append(LightningSpark(mid_point[0], mid_point[1], int(25 + charge_frac * 50)))
                
            draw_aura(frame, results.pose_landmarks.landmark, w, h, charge_frac)
            draw_cinematic_orb(frame, mid_point, int(20 + charge_frac * 55))
            
            cv2.putText(frame, f"KI CHARGE: {int(charge_frac*100)}%", (mid_point[0]-80, mid_point[1]-95),
                        cv2.FONT_HERSHEY_DUPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)

            if not pose_active:
                state = STATE_IDLE
                if charge_sound: charge_sound.stop()

            if charge_frac >= 1.0 and velocity > 380.0:  
                state = STATE_RELEASE
                beam_origin = mid_point
                beam_direction = inferred_direction
                beam_start_t = current_time
                if charge_sound: charge_sound.stop()

        elif state == STATE_RELEASE:
            elapsed = current_time - beam_start_t
            progress = elapsed / BEAM_DURATION
            
            # PROFILE FIX: Apply 35px downward and 45px outward spatial adjustments live to stick right inside hands
            if current_mid:
                beam_origin = (current_mid[0] + (inferred_direction * 45), current_mid[1] + 35)
                beam_direction = inferred_direction

            if not fire_sound_played:
                if fire_sound: fire_sound.play()
                fire_sound_played = True

            shake_val = max(0, int(18 - elapsed * 12))
            if shake_val > 0: frame = apply_camera_shake(frame, shake_val)

            draw_plasma_beam(frame, beam_origin, beam_direction, progress, current_time)
            cv2.putText(frame, "KAMEHAMEHA!!", (w // 2 - 180, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (255, 255, 255), 4, cv2.LINE_AA)

            if progress >= 1.0: state = STATE_IDLE

    else:
        if state == STATE_CHARGING:
            if lost_pose_time == 0.0: lost_pose_time = current_time
            if (current_time - lost_pose_time) > GRACE_PERIOD:
                state = STATE_IDLE
                if charge_sound: charge_sound.stop()

    particles = [p for p in particles if p.is_alive()]
    for particle in particles: particle.update_and_render(frame)

    sparks = [s for s in sparks if s.is_alive()]
    for spark in sparks: spark.render(frame)

    hud_color = (0, 140, 255) if state == STATE_RELEASE else ((0, 230, 255) if state == STATE_CHARGING else (160, 160, 160))
    cv2.rectangle(frame, (20, 20), (280, 60), (15, 15, 15), -1)
    cv2.rectangle(frame, (20, 20), (280, 60), hud_color, 1)
    cv2.putText(frame, f"ENGINE STATE: {state}", (35, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.55, hud_color, 2, cv2.LINE_AA)

    cv2.imshow("Kamehameha Engine v3.0", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'): break

cap.release()
cv2.destroyAllWindows()
pygame.quit()