#!/usr/bin/env python3
"""
SpatialInsight Backend Launcher - 直接執行
"""
import sys
import os

# 設置路徑
backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)

print("\n" + "="*60)
print("  SpatialInsight Backend")
print("="*60 + "\n")

# 導入應用
try:
    from main import app, VLM_AVAILABLE
    print(f"[OK] FastAPI app loaded")
    print(f"[OK] VLM available (lazy): {VLM_AVAILABLE}")
except Exception as e:
    print(f"[ERROR] Failed to load app: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 啟動 uvicorn
if __name__ == "__main__":
    import uvicorn
    
    print(f"\n[*] Starting uvicorn on 0.0.0.0:8000...")
    print(f"[*] Press Ctrl+C to stop\n")
    
    try:
        # 直接傳遞 app 物件，禁用訊號處理（Windows 相容性）
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info",
            loop="asyncio"
        )
    except KeyboardInterrupt:
        print("\n[*] Server stopped.")
        sys.exit(0)
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
