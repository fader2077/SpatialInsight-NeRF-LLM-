#!/usr/bin/env python3
"""
SpatialInsight Backend 啟動腳本
"""
import sys
import os

backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend")
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)

if __name__ == "__main__":
    import uvicorn
    from main import app
    
    print("\n" + "="*50)
    print("  SpatialInsight Backend")
    print("="*50 + "\n")
    
    # 使用簡單的 uvicorn.run，不指定 app 為應用物件
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
