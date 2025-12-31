"""
完整的後端功能測試
測試所有API端點並確保系統正常運行
"""
import requests
import time
import subprocess
import json

BASE_URL = "http://localhost:8000"

def check_gpu_memory():
    """檢查GPU記憶體"""
    try:
        result = subprocess.run(
            ['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'],
            capture_output=True, text=True, check=True
        )
        used, total = map(int, result.stdout.strip().split(','))
        return used, total
    except:
        return None, None

def print_section(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def test_health():
    """測試健康檢查"""
    print_section("Test 1: Health Check")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Status: {data['status']}")
            print(f"✓ VLM: {data['vlm']}")
            print(f"✓ GPU: {data['gpu']}")
            return True
        else:
            print(f"✗ Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def test_root():
    """測試根端點"""
    print_section("Test 2: Root Endpoint")
    try:
        response = requests.get(f"{BASE_URL}/", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ API Name: {data['name']}")
            print(f"✓ Version: {data['version']}")
            print(f"✓ Status: {data['status']}")
            print(f"✓ VLM Available: {data['vlm_available']}")
            print("✓ Endpoints:")
            for key, value in data['endpoints'].items():
                print(f"  - {key}: {value}")
            return True
        else:
            print(f"✗ Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def test_ollama():
    """測試Ollama VLM"""
    print_section("Test 3: Ollama VLM Service")
    try:
        # 檢查Ollama服務
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get('models', [])
            llava_models = [m for m in models if 'llava' in m['name'].lower()]
            print(f"✓ Ollama is running")
            print(f"✓ Total models: {len(models)}")
            print(f"✓ LLaVA models: {len(llava_models)}")
            for m in llava_models:
                print(f"  - {m['name']} ({m.get('size', 0) / 1024**3:.2f} GB)")
            
            # 測試簡單的文本生成
            print("\n  Testing text generation...")
            payload = {
                "model": "llava:7b",
                "prompt": "Hello, what is 2+2?",
                "stream": False
            }
            response = requests.post(
                "http://localhost:11434/api/generate",
                json=payload,
                timeout=30
            )
            if response.status_code == 200:
                result = response.json()
                print(f"✓ LLM Response: {result.get('response', '')[:100]}...")
                return True
            else:
                print(f"✗ LLM generation failed: {response.status_code}")
                return False
        else:
            print(f"✗ Ollama not accessible")
            return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def test_gpu_usage():
    """測試GPU使用情況"""
    print_section("Test 4: GPU Memory Usage")
    used, total = check_gpu_memory()
    if used and total:
        usage_pct = used / total * 100
        print(f"✓ GPU Memory Used: {used} MB / {total} MB")
        print(f"✓ Usage: {usage_pct:.1f}%")
        print(f"✓ Free: {total - used} MB")
        
        if usage_pct > 90:
            print("⚠ WARNING: High GPU memory usage (>90%)")
            return False
        elif usage_pct > 70:
            print("⚠ CAUTION: Moderate GPU memory usage (>70%)")
        else:
            print("✓ GPU memory usage is healthy")
        return True
    else:
        print("✗ Failed to check GPU memory")
        return False

def test_clip_model():
    """測試CLIP模型載入"""
    print_section("Test 5: CLIP Model")
    try:
        import torch
        import clip
        
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"✓ Device: {device}")
        
        print("  Loading CLIP model...")
        model, preprocess = clip.load("ViT-B/16", device=device)
        print("✓ CLIP ViT-B/16 loaded successfully")
        
        # 測試文本編碼
        text = clip.tokenize(["a photo of a cat"]).to(device)
        with torch.no_grad():
            text_features = model.encode_text(text)
        print(f"✓ Text encoding works (shape: {text_features.shape})")
        
        # 清理
        del model, preprocess, text, text_features
        torch.cuda.empty_cache()
        print("✓ CLIP model cleaned up")
        
        return True
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def run_all_tests():
    """執行所有測試"""
    print("\n" + "=" * 60)
    print("  SpatialInsight Backend Complete Test Suite")
    print("=" * 60)
    print(f"  Backend URL: {BASE_URL}")
    print(f"  Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    results = {}
    
    # 運行測試
    results['health'] = test_health()
    results['root'] = test_root()
    results['ollama'] = test_ollama()
    results['gpu'] = test_gpu_usage()
    results['clip'] = test_clip_model()
    
    # 匯總結果
    print_section("Test Summary")
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    failed = total - passed
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status} - {test_name.upper()}")
    
    print(f"\nTotal: {total} | Passed: {passed} | Failed: {failed}")
    
    if failed == 0:
        print("\n🎉 All tests passed! System is ready.")
    else:
        print(f"\n⚠ {failed} test(s) failed. Please check the errors above.")
    
    # 最終GPU狀態
    print_section("Final System State")
    used, total = check_gpu_memory()
    if used and total:
        print(f"GPU Memory: {used} MB / {total} MB ({used/total*100:.1f}%)")
    
    print("\n✓ Backend is running at: http://localhost:8000")
    print("✓ API Docs available at: http://localhost:8000/docs")
    print("✓ Ollama VLM running at: http://localhost:11434")
    
    return failed == 0

if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
