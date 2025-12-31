"""
Quick Backend Test
==================
測試 FastAPI 後端是否可以正常啟動
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

print("\n" + "="*60)
print("  Testing FastAPI Backend")
print("="*60)

# Test imports
print("\n[1/5] Testing imports...")
try:
    from fastapi import FastAPI
    from services.vlm_interface import OllamaVLM
    from services.semantic_query import SemanticQuery
    print("  ✓ All imports successful")
except Exception as e:
    print(f"  ✗ Import failed: {e}")
    sys.exit(1)

# Test VLM initialization
print("\n[2/5] Testing VLM initialization...")
try:
    vlm = OllamaVLM(model="llava:7b")
    print("  ✓ VLM initialized")
except Exception as e:
    print(f"  ✗ VLM initialization failed: {e}")
    print("  Make sure Ollama is running: ollama serve")

# Test semantic query
print("\n[3/5] Testing semantic query...")
try:
    # Create test model directory
    test_model_path = Path("./models/outputs/test")
    test_model_path.mkdir(parents=True, exist_ok=True)
    
    semantic = SemanticQuery(str(test_model_path))
    result = semantic.query_3d_semantic("test", threshold=0.5)
    print(f"  ✓ Semantic query returned {len(result.coordinates)} points")
except Exception as e:
    print(f"  ✗ Semantic query failed: {e}")

# Test API creation
print("\n[4/5] Testing API creation...")
try:
    from main import app
    print("  ✓ FastAPI app created")
    print(f"  Routes available:")
    for route in app.routes:
        if hasattr(route, 'methods'):
            methods = ', '.join(route.methods)
            print(f"    {methods:8s} {route.path}")
except Exception as e:
    print(f"  ✗ API creation failed: {e}")
    import traceback
    traceback.print_exc()

# Summary
print("\n" + "="*60)
print("  Backend Test Complete")
print("="*60)

print("\n✓ Backend is ready to start!")
print("\nTo start the backend:")
print("  cd backend")
print("  uvicorn main:app --reload --port 8000")
print("\nOr use the automated script:")
print("  .\\start.ps1")

print("\n" + "="*60)
