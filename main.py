import os
import sys
from contextlib import asynccontextmanager
from typing import Optional

# --- Path Ayarı (Import Hatasını Çözer) ---
# Bu dosya 'app/main.py' olduğu için, bir üst dizin (proje kökü) sys.path'e eklenir.
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# --- Opsiyonel: Hızlı JSON kütüphanesi (orjson) ---
try:
    import orjson
    class ORJSONResponse(JSONResponse):
        media_type = "application/json"
        def render(self, content) -> bytes:
            return orjson.dumps(content)
    DefaultResponseClass = ORJSONResponse
except ImportError:
    DefaultResponseClass = JSONResponse

# --- SLR Modülleri ---
try:
    from slr.models.infer import load_artifact, predict_url
except ImportError as e:
    print(f"KRİTİK HATA: 'slr' modülü yüklenemedi. Hata: {e}")
    print(f"Python Path: {sys.path}")
    load_artifact = None
    predict_url = None

# --- Ayarlar ---
# Model yolu proje köküne göre belirlenir
MODEL_PATH = os.path.join(project_root, "models", "model_v1.0.pkl")
STATIC_DIR = os.path.join(current_dir, "static")

# Global model değişkeni
ml_models = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Uygulama başlarken modeli yükler, kapanırken temizler.
    """
    if load_artifact and os.path.exists(MODEL_PATH):
        print(f"Model yükleniyor: {MODEL_PATH}")
        try:
            ml_models["artifact"] = load_artifact(MODEL_PATH)
            print("Model başarıyla yüklendi.")
        except Exception as e:
            print(f"Model yüklenirken hata oluştu: {e}")
            ml_models["artifact"] = None
    else:
        print(f"UYARI: Model dosyası bulunamadı ({MODEL_PATH}) veya import hatası var.")
        ml_models["artifact"] = None
    
    yield
    
    ml_models.clear()
    print("Model bellekten temizlendi.")

app = FastAPI(
    title="Suspicious Link Radar API",
    version="1.0",
    default_response_class=DefaultResponseClass,
    lifespan=lifespan
)

# CORS (Tarayıcı erişimi için)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Statik Dosyalar (UI)
if os.path.exists(STATIC_DIR):
    app.mount("/ui", StaticFiles(directory=STATIC_DIR, html=True), name="static")

# --- Pydantic Modelleri ---
class PredictRequest(BaseModel):
    url: str
    threshold: Optional[float] = 0.80

# --- Endpointler ---

@app.get("/")
def read_root():
    """Ana sayfa yönlendirmesi."""
    if os.path.exists(os.path.join(STATIC_DIR, "index.html")):
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))
    return {"message": "Suspicious Link Radar API is running. Go to /docs for Swagger UI."}

@app.get("/health")
def health_check():
    """Sistem sağlık durumu."""
    return {
        "status": "active",
        "model_loaded": ml_models.get("artifact") is not None,
        "backend": "orjson" if DefaultResponseClass.__name__ == "ORJSONResponse" else "json"
    }

@app.post("/predict")
def predict(request: PredictRequest):
    """URL tahmini yapar."""
    # Manuel validasyon
    if not request.url or str(request.url).strip() == "":
        raise HTTPException(status_code=400, detail="URL cannot be empty")
    
    artifact = ml_models.get("artifact")
    if artifact is None:
        raise HTTPException(status_code=503, detail="Model not loaded or not found.")
    
    try:
        result = predict_url(artifact, request.url, threshold=request.threshold)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    # Doğrudan çalıştırıldığında port ayarı
    port = int(os.getenv("PORT", 8081))
    print(f"Sunucu başlatılıyor... http://127.0.0.1:{port}")
    uvicorn.run("app.main:app", host="127.0.0.1", port=port, reload=True)