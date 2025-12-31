#!/usr/bin/env python3
"""
SpatialInsight Backend 啟動腳本 - 直接模式
"""
import sys
import os

backend_dir = r"C:\Users\kbllm\Desktop\module\splat\backend"
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)

print("\n" + "="*50)
print("  SpatialInsight Backend")
print("  (Direct Server Mode)")
print("="*50 + "\n")

from main import app, VLM_AVAILABLE
import torch

print(f"[OK] App loaded: {type(app)}")
print(f"[OK] VLM Available: {VLM_AVAILABLE}")
print(f"[OK] GPU Available: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"     Device: {torch.cuda.get_device_name(0)}")
print()

# 啟動 uvicorn
if __name__ == "__main__":
    import uvicorn
    print("[*] Starting uvicorn server on 0.0.0.0:8000...")
    print("[*] Press Ctrl+C to stop\n")
    
    try:
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n[*] Server stopped.")
        sys.exit(0)
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
