import os
import cv2
import numpy as np

# MediaPipe (varsayılan CPU yolu)
try:
    import mediapipe as mp
except Exception:
    mp = None

# ONNXRuntime (GPU/CPU hızlandırma için opsiyonel)
try:
    import onnxruntime as ort
except Exception:
    ort = None


class HandTracker:
    """
    DL + Görüntü İşleme + GPU-bilinçli el izleyici.
    Öncelik sırası:
      1) models/hand_landmarks.onnx varsa ve onnxruntime-gpu kullanılabiliyorsa -> ONNXRuntime ile çalışmayı dener
      2) Aksi halde MediaPipe Hands (CPU) kullanır.
    API:
      - process(frame_bgr) -> (x, y, landmarks) veya None
      - draw_landmarks(frame_bgr, (x,y,landmarks))
      - get_backend() -> 'onnx-gpu' | 'onnx-cpu' | 'mediapipe-cpu' | '-'
    """

    def __init__(
        self,
        max_hands: int = 1,
        detection_confidence: float = 0.6,
        tracking_confidence: float = 0.6,
        model_complexity: int = 0,
        use_onnx_if_available: bool = True,
        use_cuda_preproc: bool = True,
    ):
        self.max_hands = max_hands
        self.detection_confidence = detection_confidence
        self.tracking_confidence = tracking_confidence
        self.model_complexity = model_complexity

        # CUDA ön-işleme (cv2.cuda) desteği var mı?
        self.cuda_available = False
        try:
            self.cuda_available = cv2.cuda.getCudaEnabledDeviceCount() > 0
        except Exception:
            self.cuda_available = False
        self.use_cuda_preproc = use_cuda_preproc and self.cuda_available

        # Backend bilgisi
        self.backend = "-"

        # ONNXRuntime ile GPU çalıştırma denemesi
        self.ort_session = None
        self._ort_input = None
        self._ort_shape = None
        self._ort_outputs = []
        if use_onnx_if_available and ort is not None:
            self._init_onnx_session()

        # MediaPipe fallback
        self._mp_hands = None
        if self.ort_session is None:
            self._init_mediapipe()

        # MediaPipe bağlantıları (çizim için)
        self._connections = self._get_connections()

    def get_backend(self) -> str:
        return self.backend

    def _init_onnx_session(self):
        if ort is None:
            return
        model_path = os.path.join(os.path.dirname(__file__), "models", "hand_landmarks.onnx")
        if not os.path.exists(model_path):
            return

        try:
            available = set(ort.get_available_providers())
            providers = []
            if "CUDAExecutionProvider" in available:
                providers.append("CUDAExecutionProvider")
            providers.append("CPUExecutionProvider")  # her zaman yedek

            self.ort_session = ort.InferenceSession(model_path, providers=providers)
            self._ort_input = self.ort_session.get_inputs()[0].name
            self._ort_shape = self.ort_session.get_inputs()[0].shape  # Örn: [1,3,256,256] veya dinamik
            self._ort_outputs = [o.name for o in self.ort_session.get_outputs()]
            used = self.ort_session.get_providers()[0] if self.ort_session.get_providers() else "CPUExecutionProvider"
            self.backend = "onnx-gpu" if "CUDA" in used else "onnx-cpu"
            print(f"[HandTracker] ONNX aktif. Providers: {self.ort_session.get_providers()}")
        except Exception as e:
            print(f"[HandTracker] ONNX başlatılamadı, MediaPipe'a düşülecek. Hata: {e}")
            self.ort_session = None

    def _init_mediapipe(self):
        if mp is None:
            raise ImportError(
                "MediaPipe bulunamadı ve ONNX modeli de yok. Lütfen 'pip install mediapipe' yapın "
                "veya models/hand_landmarks.onnx ekleyin."
            )
        self._mp = mp.solutions.hands
        self._mp_drawing = mp.solutions.drawing_utils
        self._mp_styles = mp.solutions.drawing_styles
        self._mp_hands = self._mp.Hands(
            static_image_mode=False,
            max_num_hands=self.max_hands,
            min_detection_confidence=self.detection_confidence,
            min_tracking_confidence=self.tracking_confidence,
            model_complexity=int(self.model_complexity),
        )
        self.backend = "mediapipe-cpu"
        print("[HandTracker] MediaPipe (CPU) aktif.")

    def _get_connections(self):
        if mp is not None:
            return list(mp.solutions.hands.HAND_CONNECTIONS)
        return [
            (0, 1), (1, 2), (2, 3), (3, 4),       # Başparmak
            (0, 5), (5, 6), (6, 7), (7, 8),       # İşaret
            (0, 9), (9,10), (10,11), (11,12),     # Orta
            (0,13), (13,14), (14,15), (15,16),    # Yüzük
            (0,17), (17,18), (18,19), (19,20)     # Serçe
        ]

    # -------------------- Ortak Giriş İşleme --------------------

    def _bgr_to_rgb(self, frame_bgr: np.ndarray) -> np.ndarray:
        if self.use_cuda_preproc:
            try:
                gpu = cv2.cuda_GpuMat()
                gpu.upload(frame_bgr)
                gpu_rgb = cv2.cuda.cvtColor(gpu, cv2.COLOR_BGR2RGB)
                return gpu_rgb.download()
            except Exception:
                pass
        return cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)

    # -------------------- ONNXRuntime Yolu (opsiyonel) --------------------

    def _process_with_onnx(self, frame_bgr: np.ndarray):
        try:
            # Model giriş boyutu dinamik/otomatik
            h_in, w_in = 256, 256
            try:
                if isinstance(self._ort_shape, (list, tuple)) and len(self._ort_shape) >= 4:
                    maybe_h = self._ort_shape[-2]
                    maybe_w = self._ort_shape[-1]
                    if isinstance(maybe_h, int) and maybe_h > 0:
                        h_in = maybe_h
                    if isinstance(maybe_w, int) and maybe_w > 0:
                        w_in = maybe_w
            except Exception:
                pass

            rgb = self._bgr_to_rgb(frame_bgr)
            resized = cv2.resize(rgb, (w_in, h_in), interpolation=cv2.INTER_LINEAR)
            inp = resized.astype(np.float32) / 255.0
            inp = np.transpose(inp, (2, 0, 1))[None, ...]  # (1,3,H,W)

            ort_inputs = {self._ort_input: inp}
            outputs = self.ort_session.run(self._ort_outputs, ort_inputs)

            # Örnek kabul: outputs[0] -> (1,21,2) [x,y] normalized (0..1)
            pts_norm = outputs[0]
            if isinstance(pts_norm, list):
                pts_norm = np.array(pts_norm)
            pts_norm = np.squeeze(pts_norm, axis=0)  # (21,2)

            H, W = frame_bgr.shape[:2]
            pts = []
            for i in range(pts_norm.shape[0]):
                x = int(np.clip(float(pts_norm[i, 0]), 0.0, 1.0) * W)
                y = int(np.clip(float(pts_norm[i, 1]), 0.0, 1.0) * H)
                pts.append((x, y))

            if len(pts) < 21:
                return None

            x, y = pts[8]  # işaret parmağı ucu
            return (x, y, pts)

        except Exception:
            return None

    # -------------------- MediaPipe Yolu (varsayılan) --------------------

    def _process_with_mediapipe(self, frame_bgr: np.ndarray):
        img_rgb = self._bgr_to_rgb(frame_bgr)
        results = self._mp_hands.process(img_rgb)
        if not results.multi_hand_landmarks:
            return None

        h, w = frame_bgr.shape[:2]
        hand_lm = results.multi_hand_landmarks[0]  # ilk el
        pts = []
        for lm in hand_lm.landmark:
            x = int(lm.x * w)
            y = int(lm.y * h)
            pts.append((x, y))

        x, y = pts[8]
        return (x, y, pts)

    # -------------------- Genel Arayüz --------------------

    def process(self, frame_bgr: np.ndarray):
        # 1) ONNXRuntime (GPU/CPU) varsa dener
        if self.ort_session is not None:
            onnx_result = self._process_with_onnx(frame_bgr)
            if onnx_result is not None:
                return onnx_result
        # 2) MediaPipe fallback
        if self._mp_hands is not None:
            return self._process_with_mediapipe(frame_bgr)
        # 3) Hiçbiri yoksa
        return None

    def draw_landmarks(self, frame_bgr: np.ndarray, hand_result, color=(0, 255, 0)):
        if not hand_result:
            return
        try:
            _, _, pts = hand_result
        except Exception:
            return

        for (x, y) in pts:
            cv2.circle(frame_bgr, (x, y), 3, (255, 0, 0), -1)

        for a, b in self._connections:
            if 0 <= a < len(pts) and 0 <= b < len(pts):
                cv2.line(frame_bgr, pts[a], pts[b], color, 2)

    def close(self):
        try:
            if self._mp_hands is not None:
                self._mp_hands.close()
        except Exception:
            pass