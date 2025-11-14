# -*- coding: utf-8 -*-
import sys
import cv2
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QWidget, QSlider, QComboBox, QMessageBox, QGroupBox, QFormLayout, QFrame
)
from PyQt5.QtCore import Qt, QTimer, QDateTime
from PyQt5.QtGui import QImage, QPixmap

from config import (
    CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, SHOW_DEBUG, MOUSE_SMOOTHING,
    REQUEST_FPS, CAMERA_BACKEND, USE_MJPEG, MAX_NUM_HANDS, MODEL_COMPLEXITY,
    DETECTION_CONFIDENCE, TRACKING_CONFIDENCE
)
from hand_tracker import HandTracker
from mouse_controller import MouseController
from gestures import GestureController

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DeepMouse")
        self.setGeometry(100, 100, 1400, 900)
        self.setStyleSheet("""
            QMainWindow { background: #1e1e2e; }
            QLabel, QGroupBox, QComboBox { color: #cdd6f4; font-family: 'Segoe UI', 'Arial', sans-serif; }
            QGroupBox {
                background: rgba(49, 50, 68, 0.6);
                border: 2px solid #45475a;
                border-radius: 15px;
                padding: 15px;
                font-size: 16px;
            }
            QPushButton {
                background: #89b4fa; color: #1e1e2e; border: none; border-radius: 10px;
                padding: 15px; font-size: 16px; font-weight: bold; min-width: 120px;
            }
            QPushButton:hover { background: #b4befe; }
            QPushButton:disabled { background: #45475a; color: #6c7086; }
            QComboBox {
                background: #313244; border: 1px solid #45475a; border-radius: 8px;
                padding: 8px; min-width: 150px;
            }
            QSlider::groove:horizontal { background: #45475a; height: 8px; border-radius: 4px; }
            QSlider::handle:horizontal { background: #89b4fa; width: 18px; margin: -5px 0; border-radius: 9px; }
            QSlider::handle:horizontal:hover { background: #b4befe; }
        """)

        # Ana widget ve layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout()
        self.central_widget.setLayout(self.main_layout)
        self.main_layout.setSpacing(20)
        self.main_layout.setContentsMargins(20, 20, 20, 20)

        # Üst bilgi barı
        top_bar = QFrame()
        top_bar.setStyleSheet("QFrame { background: rgba(49, 50, 68, 0.6); border-radius: 15px; padding: 10px; }")
        top_layout = QHBoxLayout()
        top_bar.setLayout(top_layout)

        self.fps_label = QLabel("FPS: -")
        self.fps_label.setStyleSheet("color: #89b4fa; font-size: 18px; font-weight: bold;")
        top_layout.addWidget(self.fps_label)

        self.gesture_label = QLabel("Jest: -")
        self.gesture_label.setStyleSheet("color: #f5c2e7; font-size: 18px; font-weight: bold; margin-left: 20px;")
        top_layout.addWidget(self.gesture_label)

        self.status_label = QLabel("Durum: Hazır")
        self.status_label.setStyleSheet("color: #a6e3a1; font-size: 18px; font-weight: bold; margin-left: 20px;")
        top_layout.addWidget(self.status_label)

        self.engine_label = QLabel("Motor: -")
        self.engine_label.setStyleSheet("color: #fab387; font-size: 18px; font-weight: bold; margin-left: 20px;")
        top_layout.addWidget(self.engine_label)

        top_layout.addStretch()
        self.main_layout.addWidget(top_bar)

        # Orta bölüm (kamera ve kontroller)
        middle_layout = QHBoxLayout()
        self.main_layout.addLayout(middle_layout)

        # Kamera görüntüsü
        self.video_label = QLabel()
        self.video_label.setFixedSize(1000, 650)
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setStyleSheet("background: #11111b; border: 2px solid #313244; border-radius: 20px;")
        middle_layout.addWidget(self.video_label)

        # Alt panel (ayarlar ve butonlar)
        bottom_layout = QHBoxLayout()
        self.main_layout.addLayout(bottom_layout)

        # Ayarlar grubu
        settings_group = QGroupBox("Ayarlar")
        settings_layout = QFormLayout()
        settings_group.setLayout(settings_layout)

        # Kamera seçimi (hızlı tarama ile doldur)
        self.camera_box = QComboBox()
        self._populate_cameras()
        settings_layout.addRow("Kamera:", self.camera_box)

        # Çözünürlük seçimi
        self.resolution_box = QComboBox()
        self.resolution_box.addItems(["640x480", "800x600", "1280x720", "1920x1080"])
        # Varsayılanı config’ten türet
        try:
            self.resolution_box.setCurrentText(f"{FRAME_WIDTH}x{FRAME_HEIGHT}")
        except Exception:
            pass
        settings_layout.addRow("Çözünürlük:", self.resolution_box)

        # Smoothing ayarı
        self.smooth_slider = QSlider(Qt.Horizontal)
        self.smooth_slider.setMinimum(0)
        self.smooth_slider.setMaximum(100)
        self.smooth_slider.setValue(int(MOUSE_SMOOTHING * 100))
        settings_layout.addRow("Smoothing:", self.smooth_slider)

        # Gesture hassasiyeti
        self.gesture_slider = QSlider(Qt.Horizontal)
        self.gesture_slider.setMinimum(1)
        self.gesture_slider.setMaximum(10)
        self.gesture_slider.setValue(5)
        settings_layout.addRow("Hassasiyet:", self.gesture_slider)

        # Sınır (boundary) marjı slider (%0 - %40)
        self.boundary_slider = QSlider(Qt.Horizontal)
        self.boundary_slider.setMinimum(0)
        self.boundary_slider.setMaximum(40)
        self.boundary_margin = 10  # yüzde
        self.boundary_slider.setValue(self.boundary_margin)
        settings_layout.addRow("Sınır Marjı (%):", self.boundary_slider)

        bottom_layout.addWidget(settings_group)

        # Butonlar grubu
        button_group = QFrame()
        button_group.setStyleSheet(
            "QFrame { background: rgba(49, 50, 68, 0.6); border: 2px solid #45475a; border-radius: 15px; padding: 15px; }"
        )
        button_layout = QVBoxLayout()
        button_group.setLayout(button_layout)

        self.start_button = QPushButton("▶ Başlat")
        self.start_button.setStyleSheet("background: #a6e3a1;")
        button_layout.addWidget(self.start_button)

        self.stop_button = QPushButton("⏹ Durdur")
        self.stop_button.setStyleSheet("background: #f38ba8;")
        self.stop_button.setEnabled(False)
        button_layout.addWidget(self.stop_button)

        self.help_button = QPushButton("Yardım")
        self.help_button.setStyleSheet("background: #fab387;")
        button_layout.addWidget(self.help_button)

        self.exit_button = QPushButton("✖ Çıkış")
        self.exit_button.setStyleSheet("background: #f38ba8;")
        button_layout.addWidget(self.exit_button)

        bottom_layout.addWidget(button_group)

        # Timer
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)

        # Event bağlantıları
        self.start_button.clicked.connect(self.start_system)
        self.stop_button.clicked.connect(self.stop_system)
        self.exit_button.clicked.connect(self.close)
        self.help_button.clicked.connect(self.show_help)
        self.gesture_slider.valueChanged.connect(self.on_gesture_sensitivity_changed)
        self.boundary_slider.valueChanged.connect(self.on_boundary_changed)

        self.running = False

        # FPS ölçüm değişkenleri
        self._frame_count = 0
        self._last_fps_time = QDateTime.currentDateTime()
        self._current_fps = 0

        # Nesneler
        self.cap = None
        self.hand_tracker = None
        self.mouse_controller = None
        self.gesture_controller = None

    def _populate_cameras(self, max_index=3):
        self.camera_box.clear()
        # Config’te kamera indeksi varsa onu öne al
        indices = list(range(0, max_index + 1))
        if isinstance(CAMERA_INDEX, int) and CAMERA_INDEX not in indices:
            indices.insert(0, CAMERA_INDEX)
        seen = set()
        for idx in indices:
            if idx in seen:
                continue
            seen.add(idx)
            label = f"Kamera {idx}"
            self.camera_box.addItem(label, idx)
        try:
            # Varsayılan seçimi yap
            default_row = max(0, indices.index(CAMERA_INDEX) if CAMERA_INDEX in indices else 0)
            self.camera_box.setCurrentIndex(default_row)
        except Exception:
            pass

    def draw_boundary_box(self, frame):
        h, w = frame.shape[:2]
        margin_ratio = self.boundary_margin / 100.0
        x1 = int(w * margin_ratio)
        y1 = int(h * margin_ratio)
        x2 = int(w * (1 - margin_ratio))
        y2 = int(h * (1 - margin_ratio))
        overlay = frame.copy()
        cv2.rectangle(overlay, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
        return (x1, y1, x2, y2)

    def _open_camera(self, cam_index, width, height):
        backend = (CAMERA_BACKEND or "").lower() if isinstance(CAMERA_BACKEND, str) else ""
        backend_flag = cv2.CAP_DSHOW if backend == "dshow" else 0
        try:
            cap = cv2.VideoCapture(cam_index, backend_flag)
        except Exception:
            cap = cv2.VideoCapture(cam_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        if REQUEST_FPS and REQUEST_FPS > 0:
            try:
                cap.set(cv2.CAP_PROP_FPS, REQUEST_FPS)
            except Exception:
                pass
        if USE_MJPEG:
            try:
                fourcc = cv2.VideoWriter_fourcc(*"MJPG")
                cap.set(cv2.CAP_PROP_FOURCC, fourcc)
            except Exception:
                pass
        return cap

    def start_system(self):
        try:
            cam_index = self.camera_box.currentData()
            if cam_index is None:
                cam_index = self.camera_box.currentIndex()
            res_text = self.resolution_box.currentText()
            width, height = map(int, res_text.split("x"))

            self.cap = self._open_camera(cam_index, width, height)
            if not self.cap or not self.cap.isOpened():
                QMessageBox.critical(self, "Kamera Hatası", "Kamera açılamadı. Başka bir uygulama kullanıyor olabilir.")
                return

            smoothing_value = self.smooth_slider.value() / 100
            if smoothing_value < 0.01:
                smoothing_value = 0.0

            try:
                self.hand_tracker = HandTracker(
                    max_hands=MAX_NUM_HANDS,
                    detection_confidence=DETECTION_CONFIDENCE,
                    tracking_confidence=TRACKING_CONFIDENCE,
                    model_complexity=MODEL_COMPLEXITY,
                )
            except Exception as e:
                self.stop_system()
                QMessageBox.critical(
                    self, "İzleyici Başlatma Hatası",
                    f"El izleyici başlatılamadı.\n\n{e}\n\n"
                    "Lütfen 'mediapipe' yükleyin veya 'models/hand_landmarks.onnx' ekleyin."
                )
                return

            self.mouse_controller = MouseController(camera_width=width, camera_height=height, smoothing=smoothing_value)
            self.gesture_controller = GestureController(self.mouse_controller)
            self.gesture_controller.set_sensitivity(self.gesture_slider.value())

            # Engine bilgisi
            try:
                self.engine_label.setText(f"Motor: {self.hand_tracker.get_backend()}")
            except Exception:
                self.engine_label.setText("Motor: -")

            self.running = True
            self.status_label.setText("Durum: Aktif")
            self.gesture_label.setText("Jest: -")
            self.start_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            # ~66 FPS hedef, UI için dengeli
            self.timer.start(15)
        except Exception as e:
            QMessageBox.critical(self, "Başlatma Hatası", f"Sistem başlatılamadı.\n\n{e}")

    def stop_system(self):
        self.running = False
        try:
            self.timer.stop()
        except Exception:
            pass
        if self.cap:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None
        if self.hand_tracker:
            try:
                self.hand_tracker.close()
            except Exception:
                pass
            self.hand_tracker = None
        self.video_label.clear()
        self.status_label.setText("Durum: Durduruldu")
        self.gesture_label.setText("Jest: -")
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)

    def update_frame(self):
        if not self.running or not self.cap:
            return
        ok, frame = self.cap.read()
        if not ok or frame is None:
            self.status_label.setText("Kamera görüntüsü alınamadı")
            return

        try:
            frame = cv2.flip(frame, 1)
            boundary_box = self.draw_boundary_box(frame)

            hand_result = None
            try:
                hand_result = self.hand_tracker.process(frame)
            except Exception:
                hand_result = None

            if hand_result and isinstance(hand_result, tuple) and len(hand_result) == 3:
                x, y, hand_landmarks = hand_result
                try:
                    self.gesture_controller.handle_gestures(hand_landmarks, frame)
                except Exception:
                    pass
                try:
                    self.mouse_controller.move_mouse(x, y, boundary_box)
                except Exception:
                    pass
                if SHOW_DEBUG:
                    try:
                        self.hand_tracker.draw_landmarks(frame, hand_result)
                    except Exception:
                        pass
                self.status_label.setText(
                    "Durum: Aktif (İç Alan)" if self.is_within_boundary(x, y, boundary_box) else "Durum: Aktif (Dış Alan)"
                )
            else:
                self.status_label.setText("Durum: El bulunamadı")

            gesture_info = getattr(self.gesture_controller, "last_gesture", None)
            self.gesture_label.setText(f"Jest: {gesture_info}" if gesture_info else "Jest: -")

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_frame.shape
            bytes_per_line = ch * w
            qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(qt_image).scaled(
                self.video_label.width(), self.video_label.height(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.video_label.setPixmap(pixmap)

            # FPS ölçümü
            self._frame_count += 1
            now = QDateTime.currentDateTime()
            elapsed = self._last_fps_time.msecsTo(now)
            if elapsed >= 1000:
                self._current_fps = self._frame_count * 1000 // max(1, elapsed)
                self.fps_label.setText(f"FPS: {self._current_fps}")
                self._frame_count = 0
                self._last_fps_time = now
        except Exception:
            # Görüntü güncelleme sırasında bir hata olsa bile döngüyü sağlam tut
            pass

    def is_within_boundary(self, x, y, boundary_box):
        x1, y1, x2, y2 = boundary_box
        return x1 <= x <= x2 and y1 <= y <= y2

    def on_gesture_sensitivity_changed(self, val: int):
        if self.gesture_controller:
            try:
                self.gesture_controller.set_sensitivity(val)
            except Exception:
                pass

    def on_boundary_changed(self, val: int):
        self.boundary_margin = int(val)  # yüzde

    def show_help(self):
        msg = QMessageBox(self)
        msg.setWindowTitle("Yardım ve Kullanım Kılavuzu")
        msg.setText(
            "1) '▶ Başlat' ile sistemi başlatın.\n"
            "2) Yeşil çerçevenin içinde el hareketleriniz fare imlecini kontrol eder.\n"
            "3) Kısa pinch: Sol tık / hızlı iki kez: Çift tık; uzun pinch: Sürükle.\n"
            "4) Başparmak + orta parmak: Sağ tık (basılı).\n"
            "5) Hassasiyet ve sınır marjını ayarlayabilirsiniz.\n"
            "6) '⏹ Durdur' ile sistemi durdurun; '✖ Çıkış' ile programı kapatın."
        )
        msg.setIcon(QMessageBox.Information)
        msg.exec_()

    def closeEvent(self, event):
        self.stop_system()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())