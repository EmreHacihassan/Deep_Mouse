# -*- coding: utf-8 -*-
# Genel uygulama ayarları

# Kamera
CAMERA_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
REQUEST_FPS = 60                # Kamera için hedef FPS (istek)
CAMERA_BACKEND = "dshow"        # Windows: dshow (DirectShow)
USE_MJPEG = True                # MJPG sıkıştırma iste

# İşleme (pipeline) sınırı
PROCESS_MAX_FPS = 60            # Jest/izleme işlemenin üst limiti (Hz)

# El algılama (MediaPipe/ONNX parametreleri)
MAX_NUM_HANDS = 1
MODEL_COMPLEXITY = 0            # 0: hızlı, 1: daha doğru
DETECTION_CONFIDENCE = 0.7
TRACKING_CONFIDENCE = 0.6

# Mouse kontrol
MOUSE_SMOOTHING = 0.2           # 0-1; düşük = daha yumuşak hareket
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080

# Jest eşikleri ve zamanlamalar
CLICK_THRESHOLD = 0.04
LONG_PRESS_SEC = 0.25
DOUBLECLICK_WINDOW = 0.35

# Scroll ayarları
SCROLL_SENSITIVITY = 2.0        # Kazanç (temel çarpan)
SCROLL_EMA_ALPHA = 0.5          # EMA için alpha (0-1)
SCROLL_DEADZONE = 0.02          # Hızın altında ise görmezden gel (norm/s)
SCROLL_RATE_LIMIT_HZ = 60       # En fazla kaç kez scroll emisyonu

# Görsel debug
SHOW_DEBUG = True               # Landmark çizimi, vb.

# Fare güvenlik (pyautogui failsafe)
# True: Sol-üst köşeye ani sıçrayışta istisna ile durdurur (güvenli ama bazen istenmez)
# False: Kapatır (varsayılan)
FAILSAFE_ENABLED = False