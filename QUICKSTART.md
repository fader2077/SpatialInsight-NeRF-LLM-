# 🚀 SpatialInsight - 快速啟動指南

## ✅ 系統已就緒

恭喜！您的 SpatialInsight 系統已經完全建置並測試完成。

### 系統配置
- **GPU**: NVIDIA GeForce RTX 4090 (24GB) ✓
- **CUDA**: 12.6 ✓
- **Python**: 3.12.10 ✓
- **PyTorch**: 2.5.1+cu121 ✓
- **Ollama**: 0.13.5 + LLaVA 7B ✓
- **CLIP**: ViT-B/16 ✓

## 🎯 立即開始 (3 個步驟)

### 步驟 1: 啟動後端

```powershell
# 開啟 PowerShell 視窗
cd c:\Users\kbllm\Desktop\module\splat
.\venv\Scripts\Activate.ps1
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

成功啟動後會看到：
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

### 步驟 2: 啟動前端 (新視窗)

```powershell
# 開啟另一個 PowerShell 視窗
cd c:\Users\kbllm\Desktop\module\splat\frontend
npm install  # 首次執行需要
npm run dev
```

成功啟動後會看到：
```
VITE v5.x.x  ready in XXX ms
➜  Local:   http://localhost:3000/
```

### 步驟 3: 開啟瀏覽器

```
http://localhost:3000
```

## 🎮 快速測試流程

### 選項 A: 測試 API (不需前端)

```powershell
# 測試健康檢查
curl http://localhost:8000/health

# 測試場景列表
curl http://localhost:8000/api/scenes

# 測試 VLM (需要圖片)
curl -X POST http://localhost:8000/api/analyze `
  -H "Content-Type: application/json" `
  -d '{"scene_id":"test","question":"Describe this space","use_topdown":true}'
```

### 選項 B: 使用 Python 測試

```python
import requests

# 測試 API
response = requests.get("http://localhost:8000/health")
print(response.json())
# 輸出: {"status": "healthy", "vlm": "available", "gpu": "available"}
```

### 選項 C: 瀏覽器測試

1. 開啟 http://localhost:8000/docs (Swagger UI)
2. 嘗試各個 API 端點
3. 查看 http://localhost:3000 (前端 UI)

## 📹 處理您的第一個影片

### 1. 拍攝影片

使用手機拍攝房間影片：
- **時長**: 10-30 秒
- **速度**: 緩慢移動
- **光線**: 充足
- **解析度**: 1080p 或更高

### 2. 處理影片

```powershell
.\venv\Scripts\Activate.ps1

python backend\services\colmap_processor.py `
  --input "D:\your_room_video.mp4" `
  --output "data\processed\my_room" `
  --fps 2.0 `
  --max_frames 300
```

預計時間：約 15-20 分鐘

### 3. 訓練 LERF 模型

```powershell
python scripts\train_lerf.py `
  --data "data\processed\my_room" `
  --experiment "my_room_v1" `
  --iterations 20000 `
  --viewer
```

**RTX 4090 訓練時間**：約 1 小時

### 4. 使用系統查詢

訓練完成後：
1. 啟動系統 (步驟 1-2)
2. 在前端選擇 "my_room_v1" 場景
3. 嘗試查詢：
   - "chair" (語意查詢)
   - "Where should I place a desk?" (VLM 分析)

## 🔧 常見問題

### Q: 如何停止服務？

A: 在各個視窗按 `Ctrl+C`

### Q: 如何重啟後端？

A: 
```powershell
.\venv\Scripts\Activate.ps1
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Q: 前端連不到後端？

A: 確認後端正在運行 (http://localhost:8000/health 應該回應)

### Q: Ollama 錯誤？

A: 
```powershell
# 檢查 Ollama 狀態
ollama list

# 如果沒有運行，啟動它
ollama serve
```

### Q: GPU 記憶體不足？

A: RTX 4090 24GB 應該不會遇到此問題，但如果發生：
```yaml
# 編輯 configs/nerfstudio_config.yml
train_num_rays_per_batch: 4096  # 降低批次大小
```

## 📚 更多資源

### API 文檔
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 訓練監控
- NerfStudio Viewer: http://localhost:7007 (訓練時)

### 檔案位置
- 資料: `data/processed/`
- 模型: `models/outputs/`
- 配置: `configs/`
- 日誌: `backend/logs/`

## 🎓 下一步學習

### 1. 探索範例
```powershell
# 查看範例腳本
Get-ChildItem scripts\*.py

# 執行測試
python scripts\test_pipeline.py
```

### 2. 自訂配置
```powershell
# 編輯訓練配置
notepad configs\nerfstudio_config.yml

# 編輯 VLM 提示
notepad configs\ollama_config.json
```

### 3. 閱讀文檔
- [README.md](README.md) - 系統概述
- [DEPLOYMENT.md](DEPLOYMENT.md) - 部署指南
- [EXECUTION_REPORT.md](EXECUTION_REPORT.md) - 執行報告

## 💡 實用命令

### 檢查系統狀態
```powershell
# GPU 狀態
nvidia-smi

# Python 環境
.\venv\Scripts\Activate.ps1
pip list

# Ollama 模型
ollama list
```

### 快速測試
```powershell
# 測試 CUDA
python test_cuda.py

# 測試 VLM
python test_vlm.py

# 測試後端
python test_backend.py

# 完整測試
python scripts\test_pipeline.py
```

## 🎯 效能基準 (您的配置)

### RTX 4090 24GB
| 任務 | 預估時間 |
|------|---------|
| 影片處理 (300 幀) | 2-3 分鐘 |
| COLMAP SfM | 10-15 分鐘 |
| LERF 訓練 (20k) | 1 小時 |
| LERF 訓練 (30k) | 1.5 小時 |
| 語意查詢 | 1-2 秒 |
| VLM 推理 | 3-5 秒 |
| 俯視圖渲染 | <1 秒 |

**建議設定**：
- 批次大小: 16384 (最大)
- 採樣數: 64 (最高品質)
- 迭代次數: 30000 (完整訓練)

## 🌟 準備好了嗎？

執行以下命令開始：

```powershell
# 啟動完整系統
.\start.ps1
```

或者按照上面的步驟 1-2 手動啟動。

**祝您使用愉快！🚀**

---

如需幫助，請查看 [DEPLOYMENT.md](DEPLOYMENT.md) 或執行測試腳本。
