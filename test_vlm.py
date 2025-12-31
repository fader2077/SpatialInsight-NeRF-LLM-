"""Quick test of VLM inference"""
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from services.vlm_interface import OllamaVLM
import numpy as np

print("Testing VLM Inference...")
print("="*60)

# Create test image
test_image = np.random.randint(0, 255, (512, 512, 3), dtype=np.uint8)
print(f"✓ Created test image: {test_image.shape}")

# Initialize VLM
vlm = OllamaVLM(model="llava:7b")
print(f"✓ VLM initialized")

# Test inference
print("\nTesting inference (this may take 5-10 seconds)...")
try:
    response = vlm.generate(
        prompt="What colors do you see in this image? Answer briefly.",
        image=test_image,
        temperature=0.5
    )
    
    print(f"\n{'='*60}")
    print("VLM Response:")
    print(f"{'='*60}")
    print(response)
    print(f"{'='*60}")
    print("\n✓ VLM inference successful!")
    
except Exception as e:
    print(f"\n✗ VLM inference failed: {e}")
    import traceback
    traceback.print_exc()
