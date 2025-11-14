# DeepMouse

Derin öğrenme tabanlı el izleme ile farenizi el hareketleriyle kontrol edin. Varsayılan olarak MediaPipe (CPU) kullanır; opsiyonel olarak ONNXRuntime + ONNX model ile hızlandırmayı destekler. PyQt tabanlı GUI veya basit CLI modunda çalışır.

## Özellikler
- Sol tık: İşaret + başparmak kısa pinch; hızlı iki kez → çift tık
- Sürükle–bırak: Uzun pinch (≥ ~0.25 sn); bırakınca biter
- Sağ tık (basılı): Başparmak + orta parmak pinch
- Scroll: Pinch yokken işaret parmağını dikey hareket ettir; hıza göre kaydırma
- Ayarlanabilir hassasiyet, smoothing, sınır çerçevesi; canlı görüntü ve jest etiketi

## Sistem Gereksinimleri
- Windows 10/11 (64-bit)
- Python 3.10 (64-bit)
- Webcam
- Visual C++ Redistributable 2019+ (önerilir)

## Hızlı Başlangıç (Windows, PowerShell)

Proje klasörüne geçin:
~~~powershell
cd "C:\Users\LENOVO\Desktop\Aktif Projeler\DeepMouse"
~~~

Sanal ortam (önerilir):
~~~powershell
& "C:\Users\LENOVO\AppData\Local\Programs\Python\Python310\python.exe" -m venv .venv
.\.venv\Scripts\Activate.ps1
python -V
~~~

Test edilmiş uyumlu paket sürümleri:
~~~powershell
pip install --upgrade pip
pip install numpy==1.22.0
pip install protobuf==3.20.3
pip install mediapipe==0.10.5
pip install opencv-python==4.8.1.78
pip install PyQt5==5.15.9
pip install pyautogui==0.9.54
~~~

Alternatif (requirements.txt):
~~~powershell
pip install -r .\requirements.txt
~~~
Not: `protobuf==3.20.3` kritiktir. Daha yeni (`4.x`, `5.x`) sürümler `GetPrototype` hatasına yol açabilir.

## Çalıştırma

GUI (önerilen):
~~~powershell
python .\gui_main.py
~~~

CLI (pencere, ESC ile çıkış):
~~~powershell
python .\main.py
~~~

## Jestler
- Sol tık: İşaret + başparmak pinch (kısa). Hızlı iki kez → çift tık
- Sürükle–bırak: Pinch ≥ ~0.25 sn; süre aşılınca sol tuş basılı kalır, bırakınca biter
- Sağ tık (basılı): Başparmak + orta parmak pinch
- Scroll: Nötr modda (pinch yok), işaret parmağını yukarı/aşağı hareket ettir; hızına göre kaydırma
- Not: Yeşil sınır çerçevesinde kalmak imleç kontrolü için idealdir

## Yapı ve Akış
- `gui_main.py`: PyQt GUI; canlı görüntü, FPS, jest etiketi, ayarlar
- `main.py`: Basit pencere; ESC ile kapanır
- `hand_tracker.py`: El landmark’ları; MediaPipe (ve varsa ONNX) ile çalışır
- `gestures.py`: Sol/sağ tık, çift tık, sürükle, scroll mantığı; `pyautogui` entegrasyonu
- `mouse_controller.py`: Ekran dönüşümü, smoothing, sınır kutusu
- `config.py`: Kamera/işleme/jest parametreleri
- `utils.py`: Yardımcı fonksiyonlar (ör. `clamp`, `debounce`)

Veri yolu: Kamera → `hand_tracker.process()` → landmarks → `gestures.handle_gestures()` → `pyautogui` aksiyonları + `mouse_controller.move_mouse()`.

## Yapılandırma (config.py)
- `CAMERA_INDEX`, `FRAME_WIDTH`, `FRAME_HEIGHT`: Kamera ve çözünürlük
- `MAX_NUM_HANDS = 1`: Performans için tek el
- `DETECTION_CONFIDENCE`, `TRACKING_CONFIDENCE`: Tespit/izleme eşikleri
- `MOUSE_SMOOTHING`: 0–1; imleç yumuşatma
- `CLICK_THRESHOLD`, `LONG_PRESS_SEC`, `DOUBLECLICK_WINDOW`: Jest zaman/mesafe parametreleri
- `SCROLL_SENSITIVITY`, `SCROLL_EMA_ALPHA`, `SCROLL_DEADZONE`, `SCROLL_RATE_LIMIT_HZ`: Scroll akıcılığı ve filtrasyonu
- `SHOW_DEBUG`: Landmark çizimleri vb.
- (Varsa) Gelişmiş: `CAMERA_BACKEND="dshow"`, `USE_MJPEG=True`, `REQUEST_FPS=60` ile gecikmeyi azaltma

## ONNXRuntime (Opsiyonel Hızlandırma)
Sağlayıcıları kontrol edin:
~~~powershell
python -c "import onnxruntime as ort; print('Providers:', ort.get_available_providers())"
~~~
Model konumu: `models/hand_landmarks.onnx`. Bulunursa ONNX, aksi halde MediaPipe kullanılır.
Not: GPU için uygun `onnxruntime-gpu` kurulumu ve sürücü/donanım uyumu gerekebilir.

## Sorun Giderme

Protobuf–MediaPipe uyumsuzluğu (GetPrototype):
~~~powershell
pip uninstall -y protobuf
pip install --no-cache-dir protobuf==3.20.3
pip install --no-cache-dir mediapipe==0.10.5
python -c "import google.protobuf as p; print(p.__version__)"  # 3.20.3 görmelisiniz
~~~

NumPy / DLL hataları:
~~~powershell
pip uninstall -y numpy
pip install numpy==1.22.0
~~~

Kamera açılamıyor:
- Kamerayı kullanan diğer uygulamaları kapatın (Zoom/Teams/Discord vb.)
- `CAMERA_INDEX` değerini değiştirin veya GUI’den doğru kamerayı seçin

Scroll çok agresif/zayıf:
- `SCROLL_SENSITIVITY` ve GUI’de jest hassasiyetini birlikte ayarlayın

İmleç titriyor:
- `MOUSE_SMOOTHING` artırın, aydınlatmayı iyileştirin, kamerayı sabitleyin

Acil çıkış:
- `pyautogui` failsafe kapalı olabilir; Windows güvenli ekranı (Ctrl+Alt+Del) gibi seçenekleri kullanın

## SSS
- GUI olmadan çalışır mı? → Evet, `python .\main.py` (ESC ile çıkış)
- Kamera nasıl seçilir? → GUI’den veya `CAMERA_INDEX` ile
- Neden bu sürümler? → MediaPipe ekosisteminde `protobuf==3.20.3` ve `numpy==1.22.0` en uyumlu kombinasyonlardandır
- PowerShell tek satır Python? → `python -c "..."` biçimini kullanın

## Güvenlik ve Gizlilik
- Tüm işleme cihaz üzerinde; görüntüler buluta gönderilmez
- Kayıt yapılmaz, yalnızca canlı akış işlenir
- Kısayollar sistem düzeyinde etkili olabilir; dikkatle kullanın

## Katkı
- Hata/öneri için issue açabilirsiniz
- PR’larda odaklı, küçük ve test edilebilir değişiklikler tercih edilir
- Kod stili ve isimlendirmede tutarlılığı koruyun

## Lisans
- Bu depodaki `LICENSE` dosyası geçerlidir
- Teşekkür: MediaPipe, OpenCV, PyQt5, PyAutoGUI

cd "C:\Users\LENOVO\Desktop\Aktif Projeler\DeepMouse"
.\.venv\Scripts\Activate.ps1
python .\gui_main.py