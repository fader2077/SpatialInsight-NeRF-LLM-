# SpatialInsight 部署與執行指南

## 系統需求

### 硬體需求
- **GPU**: NVIDIA GPU 6GB+ VRAM (建議 8GB+)
- **RAM**: 16GB+ (建議 32GB)
- **儲存空間**: 50GB+ SSD

### 軟體需求
- Windows 10/11
- Python 3.10+
- CUDA 11.8+
- Node.js 18+
- Git

## 完整安裝流程

### 步驟 1: 環境設定

```powershell
# 執行自動化設定腳本
.\scripts\setup.ps1

# 手動設定 (如果自動化失敗)
# 1. 建立虛擬環境
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. 安裝 PyTorch (CUDA 11.8)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# 3. 安裝 NerfStudio
pip install nerfstudio

# 4. 安裝其他依賴
pip install -r backend\requirements.txt
```

### 步驟 2: 安裝 COLMAP

從官方網站下載預編譯版本：
https://github.com/colmap/colmap/releases

解壓並將 `bin` 資料夾加入 PATH。

### 步驟 3: 安裝 Ollama

```powershell
# 下載並安裝 Ollama
# https://ollama.com/download/windows

# 安裝完成後，下載 LLaVA 模型
ollama pull llava:7b-q4_0
```

### 步驟 4: 測試環境

```powershell
# 執行完整測試
python scripts\test_pipeline.py

# 測試特定組件
python scripts\test_pipeline.py --test gpu
python scripts\test_pipeline.py --test ollama
python scripts\test_pipeline.py --test nerfstudio
```

## 使用流程

### 方案 A: 使用測試影片 (快速開始)

```powershell
# 1. 準備測試影片 (拍攝房間影片，約 10-30 秒)
# 2. 處理影片
python backend\services\colmap_processor.py --input test_video.mp4 --output data\processed\scene001

# 3. 訓練 LERF 模型
python scripts\train_lerf.py --data data\processed\scene001 --experiment scene001 --iterations 10000

# 4. 啟動系統
.\start.ps1
```

### 方案 B: 使用 ScanNet 資料集 (學術驗證)

```powershell
# 1. 註冊並下載 ScanNet
# https://github.com/ScanNet/ScanNet

# 2. 轉換資料格式
python scripts\download_scannet.py --scannet_root data\scannet --scene scene0000_00 --output data\processed

# 3. 訓練模型
python scripts\train_lerf.py --data data\processed\scene0000_00 --experiment scannet_test --iterations 30000
```

### 方案 C: 完整系統使用

```powershell
# 1. 啟動所有服務
.\start.ps1

# 2. 開啟瀏覽器
# http://localhost:3000

# 3. 上傳影片 (透過 UI)
# 4. 等待處理完成
# 5. 選擇場景
# 6. 開始查詢與分析
```

## GPU 記憶體最佳化

### 6-8GB VRAM

```powershell
# 訓練參數
python scripts\train_lerf.py \
  --data data\processed\scene001 \
  --iterations 15000  # 減少迭代次數

# 修改配置 (configs\nerfstudio_config.yml)
train_num_rays_per_batch: 2048  # 降低批次大小
num_nerf_samples_per_ray: 32    # 減少採樣
```

### 8-12GB VRAM

```powershell
# 使用預設配置
python scripts\train_lerf.py \
  --data data\processed\scene001 \
  --iterations 20000
```

### 12GB+ VRAM

```powershell
# 完整配置
python scripts\train_lerf.py \
  --data data\processed\scene001 \
  --iterations 30000

# 使用更大批次
train_num_rays_per_batch: 8192
```

## API 使用範例

### 1. 上傳影片

```python
import requests

url = "http://localhost:8000/api/upload"
files = {"file": open("room.mp4", "rb")}
params = {"fps": 2.0, "max_frames": 300}

response = requests.post(url, files=files, params=params)
task_id = response.json()["task_id"]
print(f"Task ID: {task_id}")
```

### 2. 查詢任務狀態

```python
status_url = f"http://localhost:8000/api/tasks/{task_id}"
status = requests.get(status_url).json()
print(f"Status: {status['status']}")
print(f"Progress: {status['progress']}%")
```

### 3. 執行語意查詢

```python
query_url = "http://localhost:8000/api/query"
data = {
    "scene_id": "scene001",
    "text_prompt": "chair",
    "threshold": 0.5,
    "render_topdown": True
}

result = requests.post(query_url, json=data).json()
print(f"Found {result['num_points']} points")
print(f"Center: {result['bounding_box']['center']}")
```

### 4. VLM 空間分析

```python
analyze_url = "http://localhost:8000/api/analyze"
data = {
    "scene_id": "scene001",
    "question": "Where should I place a new desk?",
    "use_topdown": True
}

result = requests.post(analyze_url, json=data).json()
print(f"Answer: {result['answer']}")
print(f"Coordinates: {result['coordinates']}")
```

## 疑難排解

### CUDA Out of Memory

```powershell
# 1. 減少批次大小
# 編輯: configs\nerfstudio_config.yml
train_num_rays_per_batch: 2048

# 2. 使用更小的模型
ollama pull llava:7b-q4_0  # 4-bit 量化

# 3. 關閉其他 GPU 程式
nvidia-smi  # 檢查 GPU 使用情況
```

### Ollama 連接失敗

```powershell
# 1. 檢查服務狀態
ollama list

# 2. 重啟服務
Stop-Process -Name ollama -Force
ollama serve

# 3. 測試連接
curl http://localhost:11434/api/tags
```

### COLMAP 處理失敗

```powershell
# 1. 確認影片品質
# - 清晰度足夠
# - 移動緩慢
# - 充足光線

# 2. 調整參數
python backend\services\colmap_processor.py \
  --input video.mp4 \
  --fps 1.0 \       # 降低幀率
  --max_frames 200  # 減少幀數
```

### NerfStudio 訓練停滯

```powershell
# 1. 檢查資料品質
# - 至少 50 張圖像
# - 良好的特徵匹配

# 2. 降低迭代次數
python scripts\train_lerf.py \
  --iterations 10000  # 快速測試

# 3. 使用較小場景
# 拍攝較小的房間或區域
```

## 效能基準

### 訓練時間 (RTX 3080 10GB)
- 10k iterations: ~30 分鐘
- 20k iterations: ~1 小時
- 30k iterations: ~1.5 小時

### 推理時間
- 語意查詢: ~2-5 秒
- VLM 分析: ~5-10 秒
- 俯視圖渲染: ~1-2 秒

### 資料處理時間
- 影片提取 (300 幀): ~2 分鐘
- COLMAP SfM: ~10-20 分鐘
- 資料轉換: ~1 分鐘

## 最佳實踐

### 拍攝影片指南

1. **移動速度**: 緩慢且平穩
2. **重疊度**: 相鄰幀至少 70% 重疊
3. **光線**: 充足且均勻
4. **時長**: 10-30 秒
5. **解析度**: 1080p 或更高

### 訓練策略

1. **初期測試**: 使用 10k iterations 快速驗證
2. **正式訓練**: 使用 20-30k iterations
3. **監控**: 觀察 viewer 確認收斂
4. **檢查點**: 定期儲存以便恢復

### 記憶體管理

1. **訓練時**: 關閉其他 GPU 程式
2. **推理時**: 使用量化模型
3. **多場景**: 使用批次處理
4. **長期運行**: 定期清理快取

## 進階配置

### 自訂 VLM 提示

編輯 `configs\ollama_config.json`:

```json
{
  "prompts": {
    "custom_prompt": "Your custom prompt here..."
  }
}
```

### 調整 LERF 參數

編輯 `configs\nerfstudio_config.yml`:

```yaml
model:
  hashgrid_levels: 4      # 提高精度
  hashgrid_max_res: 2048  # 提高解析度
```

### 多 GPU 訓練

```powershell
python scripts\train_lerf.py \
  --data data\processed\scene001 \
  --gpus 2  # 使用 2 個 GPU
```

## 支援與社群

- GitHub Issues: 回報問題
- Discussions: 功能討論
- Documentation: 完整文檔
- Examples: 使用範例

## 授權

MIT License - 完全開源，零 API 費用
