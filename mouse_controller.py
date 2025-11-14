import pyautogui
try:
    from config import FAILSAFE_ENABLED
except Exception:
    FAILSAFE_ENABLED = False
pyautogui.FAILSAFE = bool(FAILSAFE_ENABLED)

class MouseController:
    def __init__(self, camera_width=640, camera_height=480, smoothing=0.01):
        self.screen_width, self.screen_height = pyautogui.size()
        self.camera_width = camera_width
        self.camera_height = camera_height
        self.smoothing = smoothing
        self.prev_x = None
        self.prev_y = None

    def update_camera_resolution(self, width, height):
        self.camera_width = width
        self.camera_height = height

    def clamp_to_boundary(self, x, y, boundary_box):
        x1, y1, x2, y2 = boundary_box
        
        # El Ã§erÃ§eve dÄ±ÅŸÄ±na Ã§Ä±karsa en yakÄ±n Ã§erÃ§eve noktasÄ±na kÄ±sÄ±tla
        clamped_x = max(x1, min(x2, x))
        clamped_y = max(y1, min(y2, y))
        
        # 0-1 aralÄ±ÄŸÄ±na normalize ederken sÄ±fÄ±ra bÃ¶lme korumasÄ±
        width = max(1, (x2 - x1))
        height = max(1, (y2 - y1))
        norm_x = (clamped_x - x1) / width
        norm_y = (clamped_y - y1) / height
        
        return norm_x, norm_y

    def move_mouse(self, x, y, boundary_box):
        # El pozisyonunu Ã§erÃ§eveye gÃ¶re normalize et
        norm_x, norm_y = self.clamp_to_boundary(x, y, boundary_box)
        
        # Normalize koordinatlarÄ± ekran koordinatlarÄ±na Ã§evir
        screen_x = int(norm_x * self.screen_width)
        screen_y = int(norm_y * self.screen_height)
        
        # Ekran sÄ±nÄ±rlarÄ± iÃ§inde tut
        screen_x = max(0, min(self.screen_width - 1, screen_x))
        screen_y = max(0, min(self.screen_height - 1, screen_y))
        
        # Smoothing uygula
        if self.smoothing > 0 and self.prev_x is not None and self.prev_y is not None:
            screen_x = int(self.prev_x + (screen_x - self.prev_x) * self.smoothing)
            screen_y = int(self.prev_y + (screen_y - self.prev_y) * self.smoothing)
        
        # Mouse'u hareket ettir
        pyautogui.moveTo(screen_x, screen_y)
        
        # Ã–nceki pozisyonu kaydet
        self.prev_x = screen_x
        self.prev_y = screen_y
