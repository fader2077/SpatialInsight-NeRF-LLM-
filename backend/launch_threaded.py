#!/usr/bin/env python3
"""
SpatialInsight Backend - 線程式啟動器
解決 Windows 上的 asyncio 問題
"""
import os
import sys
import threading
import time
from pathlib import Path

# 設置路徑
backend_dir = Path(__file__).parent.resolve()
sys.path.insert(0, str(backend_dir))
os.chdir(backend_dir)

print("\n" + "="*60)
print("  SpatialInsight Backend Server")
print("  (Thread-based Launcher)")
print("="*60 + "\n")

# 禁用 asyncio 訊號處理
os.environ["PYTHONASYNCIOLOOP"] = "asyncio"

def run_server():
    """在後臺線程中啟動伺服器"""
    try:
        import uvicorn
        from main import app
        
        print("[*] Starting uvicorn in background thread...")
        
        # 禁用訊號處理
        config = uvicorn.Config(
            app=app,
            host="0.0.0.0",
            port=8000,
            log_level="info"
        )
        server = uvicorn.Server(config)
        server.run()
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # 在後臺線程啟動伺服器
    server_thread = threading.Thread(target=run_server, daemon=False)
    server_thread.start()
    
    print("[*] Server thread started")
    print("[*] Waiting for server to be ready...\n")
    
    # 等待伺服器就緒
    time.sleep(3)
    
    print("[*] Server should be running on http://0.0.0.0:8000")
    print("[*] Press Ctrl+C to stop\n")
    
    try:
        server_thread.join()
    except KeyboardInterrupt:
        print("\n[*] Shutting down...")
        sys.exit(0)
