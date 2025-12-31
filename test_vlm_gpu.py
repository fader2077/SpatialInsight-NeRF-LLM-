"""
測試 Ollama VLM 與 GPU 記憶體監控
"""
import requests
import time
import subprocess

def check_gpu_memory():
    """檢查 GPU 記憶體使用"""
    try:
        result = subprocess.run(
            ['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'],
            capture_output=True, text=True, check=True
        )
        used, total = map(int, result.stdout.strip().split(','))
        print(f"GPU Memory: {used} MB / {total} MB ({used/total*100:.1f}%)")
        return used, total
    except Exception as e:
        print(f"Failed to check GPU memory: {e}")
        return None, None

print("=" * 60)
print("Testing VLM Initialization and GPU Memory")
print("=" * 60)

# 初始記憶體
print("\n[1] Initial GPU Memory:")
check_gpu_memory()

# 測試 VLM 初始化（透過觸發 API）
print("\n[2] Testing Ollama Connection...")
try:
    response = requests.get("http://localhost:11434/api/tags", timeout=5)
    if response.status_code == 200:
        models = response.json().get('models', [])
        llava_models = [m for m in models if 'llava' in m['name'].lower()]
        print(f"✓ Ollama is running")
        print(f"  LLaVA models available: {len(llava_models)}")
        for m in llava_models:
            print(f"    - {m['name']}")
    else:
        print(f"✗ Ollama error: {response.status_code}")
except Exception as e:
    print(f"✗ Ollama not reachable: {e}")

print("\n[3] GPU Memory after Ollama check:")
check_gpu_memory()

# 測試 VLM 推理（需要有圖像）
print("\n[4] Testing VLM inference...")
print("  Creating test image...")

from PIL import Image
import numpy as np

# 創建一個測試圖像
test_img = Image.fromarray(np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8))
test_img.save("test_image.png")
print("  ✓ Test image created: test_image.png")

# 測試直接調用 Ollama（不透過 FastAPI）
print("\n[5] Testing direct Ollama VLM call...")
import base64

with open("test_image.png", "rb") as f:
    img_data = base64.b64encode(f.read()).decode('utf-8')

payload = {
    "model": "llava:7b",
    "prompt": "What do you see in this image?",
    "images": [img_data],
    "stream": False
}

try:
    print("  Sending request to Ollama...")
    start_time = time.time()
    response = requests.post(
        "http://localhost:11434/api/generate",
        json=payload,
        timeout=60
    )
    elapsed = time.time() - start_time
    
    if response.status_code == 200:
        result = response.json()
        print(f"  ✓ VLM response received ({elapsed:.2f}s)")
        print(f"  Response: {result.get('response', 'N/A')[:100]}...")
    else:
        print(f"  ✗ VLM error: {response.status_code}")
        print(f"  Response: {response.text[:200]}")
        
except Exception as e:
    print(f"  ✗ VLM call failed: {e}")

print("\n[6] Final GPU Memory:")
used, total = check_gpu_memory()

if used and total:
    if used / total > 0.9:
        print("  ⚠ WARNING: GPU memory usage is high (>90%)")
        print("  Consider reducing model size or batch size")
    else:
        print("  ✓ GPU memory usage is healthy")

print("\n" + "=" * 60)
print("Testing Complete")
print("=" * 60)
