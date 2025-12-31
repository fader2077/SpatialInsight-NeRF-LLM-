#!/usr/bin/env python3
"""
直接執行 FastAPI 應用 - 簡化版本
"""
import sys
import os

backend_dir = r"C:\Users\kbllm\Desktop\module\splat\backend"
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)

print("\n" + "="*50)
print("  SpatialInsight Backend Server")
print("="*50 + "\n")

from main import app
import uvicorn

# 開始服務
print("[*] Starting server on 0.0.0.0:8000")
print("[*] API Docs: http://localhost:8000/docs")
print("[*] Press Ctrl+C to stop\n")

uvicorn.run(app, host="0.0.0.0", port=8000)
