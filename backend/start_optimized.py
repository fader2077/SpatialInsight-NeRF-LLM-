"""
GPU Memory Optimized Backend Launcher
確保 GPU 使用但避免 CUDA OOM
"""

import os
import torch
import subprocess
import sys

# ============================================================
# GPU 記憶體優化設置
# ============================================================

# 設置 PyTorch 記憶體分配策略
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "max_split_size_mb:512,expandable_segments:True"

# 限制 PyTorch 使用的 GPU 記憶體（保留一些給 Ollama）
# RTX 4090 24GB: 設置為 18GB 讓 Ollama 有 6GB 可用
os.environ["PYTORCH_CUDA_MEMORY_FRACTION"] = "0.75"

# Ollama GPU 記憶體設置 (限制為 6GB)
os.environ["OLLAMA_GPU_MEMORY_FRACTION"] = "0.25"

# 啟用 PyTorch 記憶體碎片整理
torch.cuda.empty_cache()

# ============================================================
# 檢查環境
# ============================================================

def check_environment():
    """檢查 GPU 和 CUDA 環境"""
    print("=" * 60)
    print("GPU Memory Optimized Backend")
    print("=" * 60)
    
    # 檢查 CUDA
    if not torch.cuda.is_available():
        print("⚠ WARNING: CUDA not available!")
        sys.exit(1)
    
    # 顯示 GPU 資訊
    gpu_name = torch.cuda.get_device_name(0)
    gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
    
    print(f"✓ GPU: {gpu_name}")
    print(f"✓ Total Memory: {gpu_memory:.2f} GB")
    print(f"✓ PyTorch Memory Limit: {gpu_memory * 0.75:.2f} GB")
    print(f"✓ Ollama Memory Reserve: {gpu_memory * 0.25:.2f} GB")
    
    # 測試 GPU
    try:
        test_tensor = torch.zeros(1).cuda()
        del test_tensor
        torch.cuda.empty_cache()
        print("✓ CUDA test passed")
    except Exception as e:
        print(f"✗ CUDA test failed: {e}")
        sys.exit(1)
    
    print("=" * 60)
    return True

# ============================================================
# 啟動 Backend
# ============================================================

if __name__ == "__main__":
    check_environment()
    
    # 切換到正確的目錄
    import os
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # 啟動 uvicorn
    print("\nStarting FastAPI backend with GPU optimization...")
    print("Access at: http://localhost:8000")
    print("Docs at: http://localhost:8000/docs")
    print("\nPress Ctrl+C to stop\n")
    
    try:
        import uvicorn
        # 使用較小的 worker 數避免記憶體過載
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8000,
            reload=False,  # 關閉 reload 避免重複載入模型
            workers=1,     # 單一 worker 避免記憶體倍增
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n\nShutting down gracefully...")
        torch.cuda.empty_cache()
        print("✓ GPU memory cleared")
