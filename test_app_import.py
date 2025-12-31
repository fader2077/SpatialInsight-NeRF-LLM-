#!/usr/bin/env python3
"""直接測試 main 模組匯入並檢查應用物件"""
import sys
import os

backend_dir = r"C:\Users\kbllm\Desktop\module\splat\backend"
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)

try:
    print("[1] Importing main module...")
    from main import app, VLM_AVAILABLE
    print(f"    ✓ Imported successfully")
    print(f"    ✓ VLM_AVAILABLE = {VLM_AVAILABLE}")
    print(f"    ✓ App type: {type(app)}")
    print(f"    ✓ App routes: {len(app.routes)}")
    
    print("\n[2] Checking app routes...")
    for route in app.routes[:5]:
        print(f"    - {route.path if hasattr(route, 'path') else route}")
    
    print("\n[3] Testing app directly...")
    from fastapi.testclient import TestClient
    client = TestClient(app)
    
    resp = client.get("/")
    print(f"    GET / -> {resp.status_code}")
    print(f"    Response: {resp.json()}")
    
    resp = client.get("/health")
    print(f"    GET /health -> {resp.status_code}")
    print(f"    Response: {resp.json()}")
    
    print("\n✅ APP IS WORKING! Ready for uvicorn.")
    
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
