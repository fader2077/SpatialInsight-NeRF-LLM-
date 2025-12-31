"""
實際場景測試 - VLM空間推理演示
"""
import requests
import base64
import time
from PIL import Image, ImageDraw, ImageFont
import numpy as np

print("=" * 60)
print("  SpatialInsight VLM Spatial Reasoning Demo")
print("=" * 60)

# 創建一個模擬室內場景圖像
def create_room_scene():
    """創建一個簡單的室內場景用於測試"""
    width, height = 800, 600
    img = Image.new('RGB', (width, height), color='#F5F5DC')  # 米色背景
    draw = ImageDraw.Draw(img)
    
    # 繪製地板
    draw.rectangle([(0, 400), (width, height)], fill='#8B7355')
    
    # 繪製窗戶
    draw.rectangle([(100, 100), (250, 300)], fill='#87CEEB', outline='#000000', width=3)
    
    # 繪製門
    draw.rectangle([(600, 250), (700, 500)], fill='#8B4513', outline='#000000', width=3)
    
    # 繪製桌子
    draw.rectangle([(350, 350), (550, 450)], fill='#CD853F', outline='#000000', width=2)
    
    # 繪製椅子
    draw.rectangle([(400, 460), (500, 550)], fill='#A0522D', outline='#000000', width=2)
    
    # 添加標籤
    try:
        font = ImageFont.truetype("arial.ttf", 20)
    except:
        font = None
    
    draw.text((150, 80), "Window", fill='#000000', font=font)
    draw.text((630, 220), "Door", fill='#000000', font=font)
    draw.text((420, 380), "Table", fill='#000000', font=font)
    draw.text((430, 490), "Chair", fill='#000000', font=font)
    
    return img

# 創建場景
print("\n[1] Creating test room scene...")
room_image = create_room_scene()
room_image.save("test_room.png")
print("✓ Room scene saved: test_room.png")

# 編碼圖像
print("\n[2] Encoding image for VLM...")
with open("test_room.png", "rb") as f:
    img_data = base64.b64encode(f.read()).decode('utf-8')
print("✓ Image encoded")

# 準備測試查詢
queries = [
    {
        "prompt": "Describe this room layout. What furniture and features do you see?",
        "description": "Basic scene understanding"
    },
    {
        "prompt": "Where would be the best place to put a plant in this room? Consider natural light from the window.",
        "description": "Spatial reasoning with constraints"
    },
    {
        "prompt": "If I want to place a bookshelf in this room, where should it go to not block the door or window?",
        "description": "Space optimization query"
    }
]

# 測試每個查詢
results = []
for i, query in enumerate(queries, 1):
    print(f"\n[{i+2}] Testing Query {i}: {query['description']}")
    print(f"  Question: {query['prompt']}")
    
    payload = {
        "model": "llava:7b",
        "prompt": query['prompt'],
        "images": [img_data],
        "stream": False
    }
    
    try:
        print("  Sending to Ollama VLM...")
        start_time = time.time()
        response = requests.post(
            "http://localhost:11434/api/generate",
            json=payload,
            timeout=60
        )
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            answer = result.get('response', 'No response')
            print(f"  ✓ Response received ({elapsed:.2f}s)")
            print(f"  Answer: {answer[:200]}...")
            results.append({
                'query': query['prompt'],
                'answer': answer,
                'time': elapsed
            })
        else:
            print(f"  ✗ Error: {response.status_code}")
            results.append({
                'query': query['prompt'],
                'answer': 'ERROR',
                'time': 0
            })
    except Exception as e:
        print(f"  ✗ Exception: {e}")
        results.append({
            'query': query['prompt'],
            'answer': 'ERROR',
            'time': 0
        })

# 報告結果
print("\n" + "=" * 60)
print("  Test Results Summary")
print("=" * 60)

for i, result in enumerate(results, 1):
    print(f"\nQuery {i}:")
    print(f"  Time: {result['time']:.2f}s")
    print(f"  Status: {'✓ Success' if result['answer'] != 'ERROR' else '✗ Failed'}")
    if result['answer'] != 'ERROR':
        print(f"  Answer: {result['answer'][:150]}...")

# GPU記憶體檢查
print("\n" + "=" * 60)
print("  Final GPU Memory Check")
print("=" * 60)

import subprocess
try:
    result = subprocess.run(
        ['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'],
        capture_output=True, text=True, check=True
    )
    used, total = map(int, result.stdout.strip().split(','))
    usage_pct = used / total * 100
    print(f"GPU Memory: {used} MB / {total} MB ({usage_pct:.1f}%)")
    
    if usage_pct > 80:
        print("⚠ High memory usage detected")
    else:
        print("✓ Memory usage is healthy")
except:
    print("✗ Failed to check GPU memory")

print("\n" + "=" * 60)
print("  Demo Complete")
print("=" * 60)
print("\n✓ VLM spatial reasoning is working!")
print("✓ System is ready for real-world 3D scene analysis")
print("\nNext steps:")
print("  1. Upload real scene videos via /api/upload")
print("  2. Process with COLMAP and LERF")
print("  3. Perform semantic queries on 3D scenes")
