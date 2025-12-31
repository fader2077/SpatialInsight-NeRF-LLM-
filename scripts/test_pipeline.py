"""
Complete Pipeline Test Script
============================
測試完整的 SpatialInsight 流程
"""

import os
import sys
from pathlib import Path
import time

# 添加 backend 到路徑
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

def test_imports():
    """測試所有必要的套件是否安裝"""
    print("\n" + "="*60)
    print("  Testing Imports")
    print("="*60)
    
    packages = [
        ("torch", "PyTorch"),
        ("cv2", "OpenCV"),
        ("PIL", "Pillow"),
        ("numpy", "NumPy"),
        ("requests", "Requests"),
        ("fastapi", "FastAPI"),
        ("clip", "CLIP"),
    ]
    
    failed = []
    
    for module_name, display_name in packages:
        try:
            __import__(module_name)
            print(f"✓ {display_name}")
        except ImportError as e:
            print(f"✗ {display_name}: {e}")
            failed.append(display_name)
    
    if failed:
        print(f"\n✗ Missing packages: {', '.join(failed)}")
        print("  Please run: pip install -r backend/requirements.txt")
        return False
    
    print("\n✓ All imports successful!")
    return True


def test_gpu():
    """測試 GPU 可用性"""
    print("\n" + "="*60)
    print("  Testing GPU")
    print("="*60)
    
    import torch
    
    if torch.cuda.is_available():
        print(f"✓ CUDA Available")
        print(f"  Device: {torch.cuda.get_device_name(0)}")
        print(f"  Memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB")
        
        # 測試 GPU 運算
        try:
            x = torch.randn(1000, 1000).cuda()
            y = x @ x
            print(f"✓ GPU computation test passed")
            return True
        except Exception as e:
            print(f"✗ GPU computation failed: {e}")
            return False
    else:
        print("⚠ CUDA not available, will use CPU")
        return False


def test_ollama():
    """測試 Ollama 服務"""
    print("\n" + "="*60)
    print("  Testing Ollama VLM")
    print("="*60)
    
    try:
        from services.vlm_interface import OllamaVLM
        
        vlm = OllamaVLM(model="llava:7b-q4_0")
        print("✓ Ollama connection successful")
        print(f"  Model: llava:7b-q4_0")
        return True
        
    except ConnectionError as e:
        print(f"✗ Ollama not available: {e}")
        print("  Please start Ollama: ollama serve")
        print("  And pull model: ollama pull llava:7b-q4_0")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def test_colmap():
    """測試 COLMAP"""
    print("\n" + "="*60)
    print("  Testing COLMAP")
    print("="*60)
    
    import subprocess
    
    try:
        result = subprocess.run(
            ["colmap", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            print(f"✓ COLMAP available")
            return True
        else:
            print(f"✗ COLMAP error")
            return False
            
    except FileNotFoundError:
        print("✗ COLMAP not found")
        print("  Please install COLMAP:")
        print("  https://github.com/colmap/colmap/releases")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def test_nerfstudio():
    """測試 NerfStudio"""
    print("\n" + "="*60)
    print("  Testing NerfStudio")
    print("="*60)
    
    import subprocess
    
    try:
        result = subprocess.run(
            ["ns-train", "--help"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            print(f"✓ NerfStudio available")
            return True
        else:
            print(f"✗ NerfStudio error")
            return False
            
    except FileNotFoundError:
        print("✗ NerfStudio not found")
        print("  Please install: pip install nerfstudio")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def test_vlm_inference():
    """測試 VLM 推理"""
    print("\n" + "="*60)
    print("  Testing VLM Inference")
    print("="*60)
    
    try:
        from services.vlm_interface import OllamaVLM
        from PIL import Image
        import numpy as np
        
        # 建立測試圖像
        test_image = np.random.randint(0, 255, (512, 512, 3), dtype=np.uint8)
        
        vlm = OllamaVLM(model="llava:7b-q4_0")
        
        print("  Testing image analysis...")
        response = vlm.generate(
            prompt="Describe this image briefly.",
            image=test_image,
            temperature=0.5
        )
        
        print(f"✓ VLM inference successful")
        print(f"  Response length: {len(response)} characters")
        return True
        
    except Exception as e:
        print(f"✗ VLM inference failed: {e}")
        return False


def test_semantic_query():
    """測試語意查詢系統"""
    print("\n" + "="*60)
    print("  Testing Semantic Query System")
    print("="*60)
    
    try:
        from services.semantic_query import SemanticQuery
        
        # 使用模擬模型路徑
        test_model_path = "./models/outputs/test"
        Path(test_model_path).mkdir(parents=True, exist_ok=True)
        
        semantic = SemanticQuery(test_model_path)
        
        # 測試查詢
        result = semantic.query_3d_semantic("chair", threshold=0.5)
        
        print(f"✓ Semantic query successful")
        print(f"  Found {len(result.coordinates)} points")
        
        # 測試俯視圖渲染
        topdown = semantic.render_topdown_view()
        print(f"✓ Top-down rendering successful")
        print(f"  Image shape: {topdown.shape}")
        
        return True
        
    except Exception as e:
        print(f"✗ Semantic query failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """執行所有測試"""
    print("\n" + "="*60)
    print("  SpatialInsight Pipeline Test")
    print("="*60)
    print(f"  Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    tests = [
        ("Imports", test_imports),
        ("GPU", test_gpu),
        ("COLMAP", test_colmap),
        ("NerfStudio", test_nerfstudio),
        ("Ollama", test_ollama),
        ("VLM Inference", test_vlm_inference),
        ("Semantic Query", test_semantic_query),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"\n✗ {test_name} test crashed: {e}")
            import traceback
            traceback.print_exc()
            results[test_name] = False
    
    # 總結
    print("\n" + "="*60)
    print("  Test Summary")
    print("="*60)
    
    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {status}: {test_name}")
    
    total = len(results)
    passed = sum(results.values())
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! System is ready.")
        return 0
    else:
        print("\n⚠ Some tests failed. Please fix the issues above.")
        return 1


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test SpatialInsight Pipeline")
    parser.add_argument("--test", type=str, choices=[
        "imports", "gpu", "colmap", "nerfstudio", 
        "ollama", "vlm", "semantic", "all"
    ], default="all", help="Specific test to run")
    
    args = parser.parse_args()
    
    if args.test == "all":
        exit_code = run_all_tests()
    else:
        # 執行單一測試
        test_map = {
            "imports": test_imports,
            "gpu": test_gpu,
            "colmap": test_colmap,
            "nerfstudio": test_nerfstudio,
            "ollama": test_ollama,
            "vlm": test_vlm_inference,
            "semantic": test_semantic_query,
        }
        
        success = test_map[args.test]()
        exit_code = 0 if success else 1
    
    sys.exit(exit_code)
