Hazır, sıfırdan indiren birinin bile takılmadan çalıştırabilmesi için tüm adımlar (Windows 10/11, PowerShell, Python 3.10):

## 0) Gerekenler (bir kere kurulacak)

- Windows 10/11 (64-bit)
- Python 3.10 (64-bit)
  - İndir: https://www.python.org/downloads/release/python-3100/
  - Kurulumda “Add Python to PATH” işaretleyin. İşaretlemeyi unuttuysan, komutlarda tam yolu kullanacağız.
- Webcam (dizüstü kamerası olur)
- (Önerilir) Git: https://git-scm.com/download/win
- Visual C++ Redistributable 2015–2022 (çoğu PC’de vardır): https://aka.ms/vs/17/release/vc_redist.x64.exe

## 1) Projeyi al

ZIP ile:
- “Code > Download ZIP”
- Zip’i “C:\Users\LENOVO\Desktop\Aktif Projeler\” altına çıkarın. Klasör adı: Visual_Mouse-main

Git ile:
```powershell
cd "C:\Users\LENOVO\Desktop\Aktif Projeler"
git clone https://github.com/EmreHacihassan/Visual__Mouse.git Visual_Mouse-main
cd .\Visual_Mouse-main
```

## 2) PowerShell’i proje klasöründe aç

```powershell
cd "C:\Users\LENOVO\Desktop\Aktif Projeler\Visual_Mouse-main"
```

Script çalıştırma politikası engel çıkarsa (sadece bu pencere için) izin ver:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## 3) Sanal ortam (venv) oluştur ve aktif et

```powershell
# Python 3.10 tam yolunu kullanarak venv oluştur
& "C:\Users\LENOVO\AppData\Local\Programs\Python\Python310\python.exe" -m venv .venv

# venv’i aktive et
.\.venv\Scripts\Activate.ps1

# Python ve pip sürümünü kontrol (opsiyonel)
python -V
pip -V
```

## 4) Bağımlılıkları kur (sağlam sırayla)

Protobuf–MediaPipe uyumsuzluğu yaşanmaması için önce protobuf’u sabitle, sonra diğerlerini kur.

```powershell
# Aracıları güncelle
python -m pip install -U pip setuptools wheel

# Protobuf’u sabitle
pip uninstall -y protobuf
pip install --no-cache-dir "protobuf==3.20.3"

# Uyumlu MediaPipe sürümü (0.10.x)
pip install --no-cache-dir --force-reinstall "mediapipe>=0.10.11,<0.11"

# Proje gereksinimleri (OpenCV, PyQt5, onnxruntime-gpu vs.)
pip install -r .\requirements.txt

# pyautogui yoksa ekle (mouse kontrolü için gerekli)
pip install --no-cache-dir pyautogui

# Eski bytecode’ları temizle (güvenli)
Get-ChildItem -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force
```

Sürüm doğrula:
```powershell
python -c "import mediapipe as mp; from google.protobuf import __version__ as pv; import PyQt5; print('mediapipe:', mp.__version__); print('protobuf:', pv)"
```
Beklenen: mediapipe 0.10.x ve protobuf 3.20.3.

## 5) Uygulamayı çalıştır

GUI (önerilen):
```powershell
python .\gui_main.py
```

CLI (ESC ile çıkar):
```powershell
python .\main.py
```

Ekranda “Engine: …” etiketi görünecek:
- Engine: mediapipe-cpu → CPU üzerinde çalışıyor (varsayılan, gayet iyi).
- Engine: onnx-cpu → ONNX var ama GPU provider yok (CPU).
- Engine: onnx-gpu → GPU aktif (daha hızlı; opsiyonel).

## 6) Kullanım

- “▶ Başlat”a tıklayın.
- Yeşil çerçevenin içinde elinizi hareket ettirin:
  - İşaret + başparmak kısa pinch: Sol tık (hızlı iki kez: çift tık)
  - Uzun pinch (≥ ~0.25 sn): Sürükle başlat; bırakınca sürükle biter
  - Başparmak + orta parmak pinch: Sağ tık (basılı)
  - Pinch ve sağ tık yokken, işaret parmağını yukarı/aşağı hızlı oynatmak: scroll
- “Hassasiyet” slider’ını arttırıp azaltarak jestlerin tetiklenme hassasiyetini ayarlayın.
- “Sınır Marjı (%)” ile yeşil kutunun genişliğini ayarlayın.

## 7) (İsteğe bağlı) GPU hızlandırmayı aç

1) ONNXRuntime GPU sağlayıcıyı kontrol et:
```powershell
python -c "import onnxruntime as ort; print('providers:', ort.get_available_providers())"
```
- Çıktıda 'CUDAExecutionProvider' yoksa, GPU devre dışıdır (sürücü/uyumluluk gerekir).

2) ONNX modelini yerleştir:
```powershell
New-Item -ItemType Directory -Force -Path .\models | Out-Null
# hand_landmarks.onnx dosyanı buraya kopyala:
# C:\Users\LENOVO\Desktop\Aktif Projeler\Visual_Mouse-main\models\hand_landmarks.onnx
```

3) Uygulamayı çalıştır:
```powershell
python .\gui_main.py
```
Engine: onnx-gpu görürsen GPU devrede demektir. Aksi halde otomatik olarak MediaPipe-CPU’da çalışır.

Not: onnxruntime-gpu ile CUDA sürüm uyumu gerekebilir. Sağlayıcı listesinde sadece CPU görünüyorsa NVIDIA sürücünü güncelle.

## 8) En sık karşılaşılan sorunlar ve çözümleri

- Hata: AttributeError: 'MessageFactory'/'SymbolDatabase' has no attribute 'GetPrototype'  
  Neden: protobuf sürümü çok yeni; MediaPipe ile uyumsuz.  
  Çözüm:
  ```powershell
  pip uninstall -y protobuf
  pip install --no-cache-dir protobuf==3.20.3
  pip install --no-cache-dir --force-reinstall "mediapipe>=0.10.11,<0.11"
  Get-ChildItem -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force
  ```

- Hata: ModuleNotFoundError: No module named 'pyautogui'  
  Çözüm:
  ```powershell
  pip install --no-cache-dir pyautogui
  ```

- Kamera açılmıyor (Kamera Hatası):
  - Başka uygulama kamera kullanıyor olabilir (Teams/Zoom kapatın).
  - Windows Ayarları > Gizlilik > Kamera: Uygulamalara izin verin.
  - “Kamera 0” yerine farklı indeks gerekiyorsa `config.py` `CAMERA_INDEX` değiştirin veya GUI’de seçenek ekleyin.

- Siyah ekran/Donma:
  - Pencereden “Stop” → tekrar “Start”.
  - “Smoothing” 0 yapıp test edin (yük azalır).
  - Farklı çözünürlük deneyin (640x480 ile başlayın).

- PyQt5/SIP uyarıları:
  - DeprecationWarning zararsız; sürümler uyumlu.

## 9) RAM/VRAM kullanımı görmek (opsiyonel)

- GPU VRAM (NVIDIA):
```powershell
nvidia-smi --query-gpu=name,memory.total,memory.used,utilization.gpu --format=csv,noheader
nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv,noheader
```

- RAM (bu Python süreci):
```powershell
# psutil yoksa: pip install psutil
python -c "import os, psutil; p=psutil.Process(os.getpid()); print('RSS MB:', round(p.memory_info().rss/1024/1024,1))"
```

## 10) Güncelleme/reset

Sanal ortamı silip baştan kurmak istersen:
```powershell
deactivate
Remove-Item -Recurse -Force .\.venv
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# 4. adımdaki kurulumları tekrarla
```

## 11) Çalıştırma kısa yolu

Her seferinde:
```powershell
cd "C:\Users\LENOVO\Desktop\Aktif Projeler\Visual_Mouse-main"
.\.venv\Scripts\Activate.ps1
python .\gui_main.py
```
Not: Sabit/denenmiş paketler için 'requirements-stable.txt' de kullanılabilir.
