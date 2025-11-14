import pyautogui
import math
import time
from types import SimpleNamespace
from config import (
    SCROLL_SENSITIVITY,
    SCROLL_EMA_ALPHA,
    SCROLL_DEADZONE,
    SCROLL_RATE_LIMIT_HZ,
    LONG_PRESS_SEC,
    DOUBLECLICK_WINDOW,
)

class GestureController:
    """
    Jest kontrolü:
    - Kısa pinch (başparmak-index): Sol tık / kısa aralıklı iki kez: çift tık
    - Uzun pinch (≥LONG_PRESS_SEC): Sürükle-Bırak (sol tuş basılı)
    - Başparmak-orta parmak pinch: Sağ tık (basılı)
    - Scroll: Pinch yokken index parmağın dikey hareket hızına göre teker kaydırma
    Not: landmarks hem MediaPipe objesi hem de (x,y) piksel listesi olabilir.
    """
    def __init__(self, mouse_controller):
        self.mouse_controller = mouse_controller
        self.last_gesture = None

        # Durumlar
        self.dragging = False
        self.pinch_active = False
        self.pinch_started_at = 0.0
        self.right_down = False
        self.last_click_time = 0.0

        # Hassasiyet (1..10)
        self.sensitivity = 5

        # Scroll için geçmiş + filtre
        self._prev_index_y = None
        self._prev_time = None
        self._scroll_v_ema = None
        self._last_scroll_emit = 0.0

    def set_sensitivity(self, level: int):
        self.sensitivity = max(1, min(10, int(level)))

    def _to_normalized_landmarks(self, landmarks_obj_or_pts, frame):
        if hasattr(landmarks_obj_or_pts, "landmark"):
            return landmarks_obj_or_pts
        h, w = frame.shape[:2]
        norm = []
        for (px, py) in landmarks_obj_or_pts:
            nx = max(0.0, min(1.0, px / max(1, w)))
            ny = max(0.0, min(1.0, py / max(1, h)))
            norm.append(SimpleNamespace(x=nx, y=ny))
        return SimpleNamespace(landmark=norm)

    @staticmethod
    def _dist(a, b):
        return math.hypot(a.x - b.x, a.y - b.y)

    def _update_scroll(self, index_tip_y_norm, now):
        # Scroll modu: pinch yok, sağ tık yok, drag yokken dikey hız
        if self._prev_index_y is None or self._prev_time is None:
            self._prev_index_y = index_tip_y_norm
            self._prev_time = now
            self._scroll_v_ema = 0.0
            self._last_scroll_emit = 0.0
            return

        dy = index_tip_y_norm - self._prev_index_y   # + aşağı, - yukarı
        dt = max(1e-3, now - self._prev_time)
        inst_speed = dy / dt  # /s cinsinden

        # EMA ile hız yumuşatma
        alpha = max(0.0, min(1.0, SCROLL_EMA_ALPHA))
        if self._scroll_v_ema is None:
            self._scroll_v_ema = inst_speed
        else:
            self._scroll_v_ema = alpha * inst_speed + (1.0 - alpha) * self._scroll_v_ema

        v = self._scroll_v_ema

        # Deadzone: küçük titreşimleri yoksay
        if abs(v) < SCROLL_DEADZONE:
            v = 0.0

        # Kazanç; hassasiyete göre çarp
        gain = SCROLL_SENSITIVITY * (self.sensitivity / 5.0)
        amount = int(-v * gain)  # pyautogui.scroll(+): yukarı

        # Rate limit
        min_dt = 1.0 / max(1.0, SCROLL_RATE_LIMIT_HZ)
        if abs(amount) >= 1 and (now - self._last_scroll_emit) >= min_dt:
            pyautogui.scroll(amount)
            self.last_gesture = "Scroll Up" if amount > 0 else "Scroll Down"
            self._last_scroll_emit = now

        self._prev_index_y = index_tip_y_norm
        self._prev_time = now

    def handle_gestures(self, hand_landmarks, frame):
        lm = self._to_normalized_landmarks(hand_landmarks, frame)
        if not hasattr(lm, "landmark") or len(lm.landmark) < 21:
            self.last_gesture = "Yetersiz landmark"
            return

        thumb_tip = lm.landmark[4]
        index_tip = lm.landmark[8]
        middle_tip = lm.landmark[12]

        # Hassasiyete göre eşikler
        base = 0.065
        scale = (11 - self.sensitivity) / 10.0  # 0..1
        pinch_thresh = base * (0.6 + 0.8 * scale)
        right_thresh = base * (0.6 + 0.8 * scale)

        now = time.time()

        # Sol tık / sürükle: başparmak-index
        pinch = self._dist(thumb_tip, index_tip) < pinch_thresh

        # Pinch başladı
        if pinch and not self.pinch_active:
            self.pinch_active = True
            self.pinch_started_at = now

        # Pinch bitti
        if self.pinch_active and not pinch:
            if self.dragging:
                pyautogui.mouseUp(button='left')
                self.dragging = False
                self.last_gesture = "Sürükle Bitti"
            else:
                if (now - self.last_click_time) < DOUBLECLICK_WINDOW:
                    pyautogui.doubleClick(button='left')
                    self.last_gesture = "Çift Tık"
                else:
                    pyautogui.click(button='left')
                    self.last_gesture = "Sol Tık"
                self.last_click_time = now
            self.pinch_active = False

        # Uzun bas -> sürüklemeye geç
        if self.pinch_active and not self.dragging and (now - self.pinch_started_at) > LONG_PRESS_SEC:
            pyautogui.mouseDown(button='left')
            self.dragging = True
            self.last_gesture = "Sürükle Başladı"

        # Sağ tık (başparmak-orta parmak); sürükleme yokken devreye girsin
        right_pinch = self._dist(thumb_tip, middle_tip) < right_thresh
        if right_pinch and not self.right_down and not self.dragging:
            pyautogui.mouseDown(button='right')
            self.right_down = True
            self.last_gesture = "Sağ Tık (Basılı)"
        elif not right_pinch and self.right_down:
            pyautogui.mouseUp(button='right')
            self.right_down = False

        # Scroll (yalnızca nötr modda)
        if not self.pinch_active and not self.dragging and not self.right_down:
            self._update_scroll(index_tip.y, now)
        else:
            # Mod değiştiyse scroll referansını sıfırla
            self._prev_index_y = None
            self._prev_time = None
            self._scroll_v_ema = None
            if not self.pinch_active and not self.dragging and not self.right_down:
                self.last_gesture = "Takip: Parmağı izliyor"