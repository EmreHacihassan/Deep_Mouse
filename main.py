import threading
import time
import cv2

from config import (
    CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, REQUEST_FPS, CAMERA_BACKEND, USE_MJPEG,
    PROCESS_MAX_FPS, MAX_NUM_HANDS, MODEL_COMPLEXITY, DETECTION_CONFIDENCE,
    TRACKING_CONFIDENCE, SHOW_DEBUG
)
from hand_tracker import HandTracker
from mouse_controller import MouseController
from gestures import GestureController

def _open_camera(index: int, width: int, height: int, fps: int, backend: str, use_mjpeg: bool):
    cap = None
    backend_flag = 0
    if backend.lower() == "dshow":
        backend_flag = cv2.CAP_DSHOW
    try:
        cap = cv2.VideoCapture(index, backend_flag)
    except Exception:
        cap = cv2.VideoCapture(index)

    # Çözünürlük ve FPS iste
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    if fps > 0:
        cap.set(cv2.CAP_PROP_FPS, fps)

    # MJPG FOURCC iste (Windows'ta USB kameralar için faydalı)
    if use_mjpeg:
        try:
            fourcc = cv2.VideoWriter_fourcc(*"MJPG")
            cap.set(cv2.CAP_PROP_FOURCC, fourcc)
        except Exception:
            pass

    return cap

def main():
    cap = _open_camera(CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, REQUEST_FPS, CAMERA_BACKEND, USE_MJPEG)
    if not cap or not cap.isOpened():
        print("Kamera açılamadı.")
        return

    # Yardımcı sınıflar
    hand_tracker = HandTracker(
        max_hands=MAX_NUM_HANDS,
        detection_confidence=DETECTION_CONFIDENCE,
        tracking_confidence=TRACKING_CONFIDENCE,
        model_complexity=MODEL_COMPLEXITY,
    )
    mouse_controller = MouseController(camera_width=FRAME_WIDTH, camera_height=FRAME_HEIGHT)
    gesture_controller = GestureController(mouse_controller)

    # Yakalama thread'i: en güncel kareyi sakla
    latest_lock = threading.Lock()
    latest_frame = {"img": None}
    stop = threading.Event()

    def capture_loop():
        while not stop.is_set():
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.005)
                continue
            frame = cv2.flip(frame, 1)
            with latest_lock:
                latest_frame["img"] = frame

    t = threading.Thread(target=capture_loop, daemon=True)
    t.start()

    last_proc = 0.0
    min_proc_dt = 1.0 / max(1.0, PROCESS_MAX_FPS)

    try:
        while True:
            with latest_lock:
                frame = None if latest_frame["img"] is None else latest_frame["img"].copy()
            if frame is None:
                time.sleep(0.005)
                continue

            now = time.time()
            if (now - last_proc) < min_proc_dt:
                # Fazla işlem yapmamak için bekle
                time.sleep(0.001)
                continue
            last_proc = now

            # El tespiti
            hand_result = hand_tracker.process(frame)
            if hand_result:
                if isinstance(hand_result, tuple) and len(hand_result) == 3:
                    x, y, pts = hand_result
                    gesture_controller.handle_gestures(pts, frame)
                    boundary_box = (0, 0, frame.shape[1] - 1, frame.shape[0] - 1)
                    mouse_controller.move_mouse(x, y, boundary_box)
                    if SHOW_DEBUG:
                        hand_tracker.draw_landmarks(frame, hand_result)
                else:
                    gesture_controller.handle_gestures(hand_result, frame)
                    if SHOW_DEBUG:
                        h, w = frame.shape[:2]
                        pts = []
                        for lm in getattr(hand_result, "landmark", []):
                            pts.append((int(lm.x * w), int(lm.y * h)))
                        hand_tracker.draw_landmarks(frame, (0, 0, pts))

            # Görüntüyü göster
            cv2.imshow("El ile Fare Kontrolü", frame)
            if cv2.waitKey(1) & 0xFF == 27:  # ESC
                break

    finally:
        stop.set()
        try:
            t.join(timeout=1.0)
        except Exception:
            pass
        try:
            cap.release()
        except Exception:
            pass
        hand_tracker.close()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()