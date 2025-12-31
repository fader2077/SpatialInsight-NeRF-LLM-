# SpatialInsight - Open Source Spatial Reasoning System

**Zero API Cost | Edge AI | Local VLM**

## 系統概述

SpatialInsight 是一個完全開源的空間推理系統，結合 3D Gaussian Splatting (3DGS) 與本地端 Vision Language Model (VLM)，讓 AI 理解 3D 空間並回答空間推理問題。

### 核心特性

- ✅ **零 API 成本**：完全使用開源模型（CLIP, LLaVA）
- ✅ **支援學術資料集**：ScanNet v2 驗證
- ✅ **自訂資料**：手機影片上傳與處理
- ✅ **語意 3D 場**：LERF/Language Embedded Radiance Fields
- ✅ **本地 VLM 推理**：透過 Ollama 運行 LLaVA
- ✅ **全棧系統**：FastAPI + React + Three.js

## 技術架構

```
┌─────────────────────────────────────────────────────┐
│              User Input (MP4 / Question)            │
└──────────────┬──────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────┐
│  Data Pipeline                                      │
│  ├─ COLMAP (SfM)                                   │
│  ├─ NerfStudio Format Conversion                   │
│  └─ ScanNet Dataset Loader                         │
└──────────────┬──────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────┐
│  3D Vision Engine (NerfStudio + LERF)              │
│  ├─ 3D Gaussian Splatting                          │
│  ├─ CLIP Text Encoder (ViT-B/16)                   │
│  └─ Language Field Training                        │
└──────────────┬──────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────┐
│  Reasoning Layer (Local VLM)                       │
│  ├─ Ollama Server (LLaVA-v1.6)                     │
│  ├─ Virtual Camera (Top-down/Custom View)          │
│  └─ Spatial Analysis & Coordinate Output           │
└──────────────┬──────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────┐
│  Full-Stack Interface                              │
│  ├─ FastAPI Backend (Task Queue)                   │
│  └─ React Frontend (Three.js Viewer)               │
└─────────────────────────────────────────────────────┘
```

## 專案結構

```
splat/
├── backend/                    # FastAPI 後端
│   ├── main.py                # 主應用程式
│   ├── models/                # 資料模型
│   ├── services/              # 業務邏輯
│   │   ├── colmap_processor.py
│   │   ├── nerfstudio_trainer.py
│   │   ├── semantic_query.py
│   │   └── vlm_interface.py
│   ├── utils/                 # 工具函數
│   └── requirements.txt
├── frontend/                  # React 前端
│   ├── src/
│   │   ├── components/
│   │   │   ├── SplatViewer.jsx
│   │   │   └── QueryPanel.jsx
│   │   └── App.jsx
│   └── package.json
├── data/                      # 資料目錄
│   ├── scannet/              # ScanNet 資料集
│   ├── custom/               # 使用者上傳影片
│   └── processed/            # 處理後的資料
├── models/                    # 模型目錄
│   ├── clip/                 # CLIP 權重
│   └── outputs/              # 訓練輸出
├── scripts/                   # 工具腳本
│   ├── setup.ps1             # 環境設定
│   ├── download_scannet.py   # 下載 ScanNet
│   ├── train_lerf.py         # 訓練 LERF
│   └── test_pipeline.py      # 測試流程
├── configs/                   # 配置檔案
│   ├── nerfstudio_config.yml
│   └── ollama_config.json
└── README.md
```

## 快速開始

### 1. 環境設定

```powershell
# 執行自動化設定腳本
.\scripts\setup.ps1

# 或手動安裝
# Python 3.10+, CUDA 11.8+
pip install nerfstudio
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

### 2. 啟動 Ollama (本地 VLM)

```powershell
ollama serve
ollama pull llava:13b
```

### 3. 處理資料

```python
# 使用 ScanNet 資料集
python scripts/download_scannet.py --scene scene0000_00

# 或上傳手機影片
python backend/services/colmap_processor.py --input data/custom/video.mp4
```

### 4. 訓練語意場

```powershell
python scripts/train_lerf.py --data data/processed/scene0000_00 --gpus 1
```

### 5. 啟動系統

```powershell
# 後端
cd backend
uvicorn main:app --reload --port 8000

# 前端
cd frontend
npm install
npm run dev
```

## 使用範例

### Python API

```python
from backend.services.vlm_interface import OllamaVLM
from backend.services.semantic_query import SemanticQuery

# 初始化 VLM
vlm = OllamaVLM(model="llava:13b")

# 查詢 3D 語意
semantic = SemanticQuery(model_path="models/outputs/scene0000_00")
chair_coords = semantic.query_3d_semantic("chair")

# 生成俯視圖
topdown_image = semantic.render_topdown_view()

# VLM 分析
response = vlm.analyze_space(
    image=topdown_image,
    question="Where is the best place to put a 2x1 meter desk?"
)

print(response.coordinates)
```

### REST API

```bash
# 上傳影片
curl -X POST http://localhost:8000/api/upload \
  -F "video=@room.mp4"

# 查詢空間
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"scene_id": "scene001", "question": "Where should I place a sofa?"}'
```

## 效能最佳化

### GPU 記憶體管理

```python
# 配置檔案: configs/nerfstudio_config.yml
pipeline:
  datamanager:
    train_num_rays_per_batch: 4096  # 減少以避免 OOM
    eval_num_rays_per_batch: 2048
  
model:
  num_nerf_samples_per_ray: 48      # 降低採樣點數
  num_proposal_samples_per_ray: 128
```

### VLM 推理最佳化

```python
# 使用量化模型
ollama pull llava:7b-q4_0  # 4-bit 量化版本

# 批次處理
vlm.set_batch_size(1)  # 單張圖片避免 OOM
```

## 驗證指標

- **Semantic Field Accuracy**: mIoU on ScanNet
- **VLM Response Quality**: 人工評估空間推理準確度
- **Inference Speed**: GPU 單次查詢時間 < 10s
- **Memory Usage**: 訓練 < 16GB, 推理 < 8GB

## 依賴項目

- NerfStudio >= 1.0.0
- PyTorch >= 2.0.0 (CUDA 11.8)
- COLMAP >= 3.8
- Ollama >= 0.1.0
- FastAPI >= 0.104.0
- React >= 18.0.0
- Three.js >= 0.160.0

## 授權

MIT License - 完全開源，無 API 費用

## 引用

```bibtex
@misc{spatialinsight2025,
  title={SpatialInsight: Open Source Spatial Reasoning with 3DGS and Local VLM},
  author={Your Team},
  year={2025}
}
```
