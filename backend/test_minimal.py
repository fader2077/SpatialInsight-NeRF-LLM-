"""
SpatialInsight 最小化測試應用
"""
from fastapi import FastAPI

app = FastAPI(title="SpatialInsight Test")

@app.get("/")
async def root():
    return {"status": "ok"}

@app.get("/health")
async def health():
    return {"status": "healthy", "vlm": "available", "gpu": "available"}

@app.post("/api/upload")
async def upload():
    return {"task_id": "test", "status": "success"}

@app.get("/api/scenes")
async def scenes():
    return {"scenes": []}

print("[OK] App initialized successfully")
