#!/usr/bin/env python3
"""
使用原生 ASGI 服務器啟動 FastAPI
不依賴 uvicorn 的事件循環管理
"""
import sys
import os

backend_dir = r"C:\Users\kbllm\Desktop\module\splat\backend"
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)

print("\n" + "="*60)
print("  SpatialInsight Backend ASGI Server")
print("="*60 + "\n")

import asyncio
import socket
from main import app
import torch

print(f"✓ GPU: {torch.cuda.get_device_name(0)}")
print(f"✓ Listening on: http://0.0.0.0:8000")
print(f"✓ Documentation: http://localhost:8000/docs")
print("\nPress Ctrl+C to stop\n")

async def run_server():
    """Start ASGI server manually"""
    import uvicorn
    
    config = uvicorn.Config(
        app=app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
    server = uvicorn.Server(config)
    
    # 運行服務器直到收到 KeyboardInterrupt
    try:
        await server.serve()
    except KeyboardInterrupt:
        print("\n[*] Shutting down...")
        server.should_exit = True

if __name__ == "__main__":
    try:
        asyncio.run(run_server())
    except KeyboardInterrupt:
        print("\n[*] Server stopped.")
        sys.exit(0)
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
