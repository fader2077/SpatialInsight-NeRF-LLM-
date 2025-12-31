"""
SpatialInsight FastAPI Backend
==============================
全棧空間推理系統的後端 API
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict
from pathlib import Path
import uuid
import shutil
import asyncio
from datetime import datetime
import torch  # PyTorch for CUDA checks

# 導入內部服務
from services.colmap_processor import COLMAPProcessor
from services.vlm_interface import OllamaVLM, VLMResponse
from services.semantic_query import SemanticQuery, QueryResult

# ============================================================
# 初始化 FastAPI
# ============================================================

app = FastAPI(
    title="SpatialInsight API",
    description="Open Source Spatial Reasoning System with 3DGS and Local VLM",
    version="1.0.0"
)

# CORS 配置 (允許前端存取)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# 全域配置與狀態
# ============================================================

# 路徑配置
DATA_DIR = Path("./data")
CUSTOM_DIR = DATA_DIR / "custom"
PROCESSED_DIR = DATA_DIR / "processed"
MODELS_DIR = Path("./models/outputs")

# 建立目錄
for dir_path in [CUSTOM_DIR, PROCESSED_DIR, MODELS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# VLM 延遲初始化
_vlm_instance = None
_vlm_initialized = False

def get_vlm():
    """Lazy load VLM"""
    global _vlm_instance, _vlm_initialized, VLM_AVAILABLE
    if not _vlm_initialized:
        try:
            _vlm_instance = OllamaVLM(model="llava:7b")
            VLM_AVAILABLE = True
            _vlm_initialized = True
            print("✓ Ollama VLM initialized")
        except Exception as e:
            print(f"⚠ Warning: VLM not available: {e}")
            VLM_AVAILABLE = False
            _vlm_initialized = True
    return _vlm_instance

vlm = None  # 定位變數用
VLM_AVAILABLE = False

# 任務佇列 (追蹤處理進度)
tasks_status: Dict[str, Dict] = {}

# ============================================================
# Pydantic 模型
# ============================================================

class VideoUploadResponse(BaseModel):
    task_id: str
    status: str
    message: str

class TaskStatus(BaseModel):
    task_id: str
    status: str  # pending, processing, completed, failed
    progress: float  # 0-100
    message: str
    result: Optional[Dict] = None
    created_at: str
    updated_at: str

class SemanticQueryRequest(BaseModel):
    scene_id: str
    text_prompt: str
    threshold: float = 0.5
    render_topdown: bool = True

class SpatialAnalysisRequest(BaseModel):
    scene_id: str
    question: str
    use_topdown: bool = True

class SpatialAnalysisResponse(BaseModel):
    question: str
    answer: str
    coordinates: Optional[Dict] = None
    reasoning: Optional[str] = None
    visualization_url: Optional[str] = None

# ============================================================
# 根路由
# ============================================================

@app.get("/")
async def root():
    """API 根路由"""
    return {
        "name": "SpatialInsight API",
        "version": "1.0.0",
        "status": "running",
        "vlm_available": VLM_AVAILABLE,
        "endpoints": {
            "upload": "/api/upload",
            "query": "/api/query",
            "analyze": "/api/analyze",
            "tasks": "/api/tasks/{task_id}",
            "scenes": "/api/scenes"
        }
    }

@app.get("/health")
async def health_check():
    """健康檢查"""
    return {
        "status": "healthy",
        "vlm": "available" if VLM_AVAILABLE else "unavailable",
        "gpu": "available" if torch.cuda.is_available() else "unavailable"
    }

# ============================================================
# 影片上傳與處理
# ============================================================

@app.post("/api/upload", response_model=VideoUploadResponse)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    fps: float = 2.0,
    max_frames: int = 300
):
    """
    上傳影片並開始處理
    
    流程:
    1. 儲存影片
    2. 提取幀 (COLMAP)
    3. 執行 SfM
    4. 轉換為 NerfStudio 格式
    5. (可選) 訓練 LERF 模型
    """
    # 驗證檔案類型
    if not file.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="File must be a video")
    
    # 生成任務 ID
    task_id = str(uuid.uuid4())
    
    # 儲存上傳的影片
    video_path = CUSTOM_DIR / f"{task_id}.mp4"
    
    with open(video_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # 初始化任務狀態
    tasks_status[task_id] = {
        "task_id": task_id,
        "status": "pending",
        "progress": 0,
        "message": "Video uploaded, waiting for processing",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "video_path": str(video_path),
        "fps": fps,
        "max_frames": max_frames
    }
    
    # 背景處理
    background_tasks.add_task(
        process_video_task,
        task_id=task_id,
        video_path=str(video_path),
        fps=fps,
        max_frames=max_frames
    )
    
    return VideoUploadResponse(
        task_id=task_id,
        status="pending",
        message=f"Video uploaded successfully. Processing started with task ID: {task_id}"
    )

async def process_video_task(
    task_id: str,
    video_path: str,
    fps: float,
    max_frames: int
):
    """背景任務：處理影片"""
    
    def update_status(status: str, progress: float, message: str, result: Optional[Dict] = None):
        tasks_status[task_id].update({
            "status": status,
            "progress": progress,
            "message": message,
            "result": result,
            "updated_at": datetime.now().isoformat()
        })
    
    try:
        update_status("processing", 10, "Initializing COLMAP processor...")
        
        # 初始化處理器
        output_dir = PROCESSED_DIR / task_id
        processor = COLMAPProcessor(video_path, str(output_dir))
        
        # 提取幀
        update_status("processing", 20, "Extracting frames from video...")
        num_frames = processor.extract_frames(fps=fps, max_frames=max_frames)
        
        # 執行 COLMAP
        update_status("processing", 40, "Running COLMAP Structure-from-Motion...")
        success = processor.run_colmap_sfm(use_gpu=True)
        
        if not success:
            raise RuntimeError("COLMAP processing failed")
        
        # 轉換為 NerfStudio 格式
        update_status("processing", 80, "Converting to NerfStudio format...")
        nerfstudio_path = processor.convert_to_nerfstudio()
        
        # 完成
        update_status(
            "completed",
            100,
            "Processing completed successfully",
            result={
                "scene_id": task_id,
                "output_dir": str(output_dir),
                "nerfstudio_path": nerfstudio_path,
                "num_frames": num_frames,
                "ready_for_training": True
            }
        )
        
    except Exception as e:
        update_status(
            "failed",
            0,
            f"Processing failed: {str(e)}"
        )

# ============================================================
# 任務狀態查詢
# ============================================================

@app.get("/api/tasks/{task_id}", response_model=TaskStatus)
async def get_task_status(task_id: str):
    """查詢任務處理狀態"""
    if task_id not in tasks_status:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return TaskStatus(**tasks_status[task_id])

@app.get("/api/tasks")
async def list_tasks():
    """列出所有任務"""
    return {
        "tasks": list(tasks_status.values()),
        "total": len(tasks_status)
    }

# ============================================================
# 場景管理
# ============================================================

@app.get("/api/scenes")
async def list_scenes():
    """列出所有可用的場景"""
    scenes = []
    
    # 掃描處理完成的場景
    for scene_dir in PROCESSED_DIR.iterdir():
        if scene_dir.is_dir():
            scene_info = {
                "scene_id": scene_dir.name,
                "path": str(scene_dir),
                "has_colmap": (scene_dir / "colmap").exists(),
                "has_model": (MODELS_DIR / scene_dir.name).exists(),
            }
            scenes.append(scene_info)
    
    return {
        "scenes": scenes,
        "total": len(scenes)
    }

@app.get("/api/scenes/{scene_id}")
async def get_scene_info(scene_id: str):
    """取得場景詳細資訊"""
    scene_dir = PROCESSED_DIR / scene_id
    
    if not scene_dir.exists():
        raise HTTPException(status_code=404, detail="Scene not found")
    
    # 讀取場景資訊
    info = {
        "scene_id": scene_id,
        "path": str(scene_dir),
        "has_colmap": (scene_dir / "colmap").exists(),
        "has_nerfstudio": (scene_dir / "nerfstudio").exists(),
        "model_trained": (MODELS_DIR / scene_id).exists(),
    }
    
    # 如果有 transforms.json，讀取相機資訊
    transforms_file = scene_dir / "nerfstudio" / "transforms.json"
    if transforms_file.exists():
        import json
        with open(transforms_file) as f:
            transforms = json.load(f)
            info["num_frames"] = len(transforms.get("frames", []))
            info["camera_model"] = transforms.get("camera_model")
    
    return info

# ============================================================
# 3D 語意查詢
# ============================================================

@app.post("/api/query")
async def semantic_query(request: SemanticQueryRequest):
    """
    執行 3D 語意查詢
    
    範例:
    {
        "scene_id": "task_id",
        "text_prompt": "chair",
        "threshold": 0.5,
        "render_topdown": true
    }
    """
    # 檢查場景是否存在
    model_path = MODELS_DIR / request.scene_id
    
    if not model_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Model not found for scene: {request.scene_id}. Please train the model first."
        )
    
    try:
        # 初始化語意查詢系統
        semantic = SemanticQuery(str(model_path))
        
        # 執行查詢
        result = semantic.query_3d_semantic(
            request.text_prompt,
            threshold=request.threshold
        )
        
        # 生成俯視圖 (如果需要)
        topdown_url = None
        if request.render_topdown:
            topdown_image = semantic.render_topdown_view(
                highlight_query=request.text_prompt
            )
            
            # 儲存圖像
            output_path = Path("./temp") / f"topdown_{uuid.uuid4()}.jpg"
            output_path.parent.mkdir(exist_ok=True)
            
            from PIL import Image
            Image.fromarray(topdown_image).save(output_path)
            topdown_url = f"/api/files/{output_path.name}"
        
        # 構建回應
        response = {
            "text_prompt": result.text_query,
            "num_points": len(result.coordinates),
            "bounding_box": {
                "min": result.bounding_box["min"].tolist() if result.bounding_box else None,
                "max": result.bounding_box["max"].tolist() if result.bounding_box else None,
                "center": result.bounding_box["center"].tolist() if result.bounding_box else None,
            } if result.bounding_box else None,
            "topdown_view": topdown_url
        }
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")

# ============================================================
# 空間分析 (VLM)
# ============================================================

@app.post("/api/analyze", response_model=SpatialAnalysisResponse)
async def spatial_analysis(request: SpatialAnalysisRequest):
    """
    使用 VLM 進行空間分析
    
    流程:
    1. 從場景生成俯視圖或特定視角
    2. 將圖像傳送給本地 VLM (LLaVA)
    3. 返回分析結果與座標
    """
    if not VLM_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="VLM service not available. Please start Ollama: ollama serve"
        )
    
    # 檢查場景
    model_path = MODELS_DIR / request.scene_id
    if not model_path.exists():
        raise HTTPException(status_code=404, detail=f"Scene not found: {request.scene_id}")
    
    try:
        # 初始化語意查詢系統
        semantic = SemanticQuery(str(model_path))
        
        # 生成俯視圖
        if request.use_topdown:
            scene_image = semantic.render_topdown_view(
                height=5.0,
                resolution=(1024, 1024)
            )
        else:
            # TODO: 從其他視角渲染
            scene_image = semantic.render_topdown_view(resolution=(1024, 1024))
        
        # VLM 分析
        vlm_instance = get_vlm()
        if not vlm_instance:
            raise HTTPException(status_code=503, detail="VLM not available")
        
        vlm_response = vlm_instance.analyze_topdown(
            topdown_image=scene_image,
            query=request.question
        )
        
        # 儲存視覺化
        vis_path = Path("./temp") / f"analysis_{uuid.uuid4()}.jpg"
        vis_path.parent.mkdir(exist_ok=True)
        
        from PIL import Image
        Image.fromarray(scene_image).save(vis_path)
        
        return SpatialAnalysisResponse(
            question=request.question,
            answer=vlm_response.text,
            coordinates=vlm_response.coordinates,
            reasoning=vlm_response.reasoning,
            visualization_url=f"/api/files/{vis_path.name}"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

# ============================================================
# 檔案服務
# ============================================================

@app.get("/api/files/{filename}")
async def get_file(filename: str):
    """提供臨時檔案存取"""
    file_path = Path("./temp") / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(file_path)

# ============================================================
# 訓練任務 (Background)
# ============================================================

@app.post("/api/train/{scene_id}")
async def start_training(
    scene_id: str,
    background_tasks: BackgroundTasks,
    max_iterations: int = 30000,
    use_lerf: bool = True
):
    """
    開始訓練 LERF 模型
    
    這會在背景執行 ns-train 命令
    """
    scene_dir = PROCESSED_DIR / scene_id
    
    if not scene_dir.exists():
        raise HTTPException(status_code=404, detail="Scene not found")
    
    # 建立訓練任務
    train_task_id = f"train_{scene_id}"
    
    tasks_status[train_task_id] = {
        "task_id": train_task_id,
        "status": "pending",
        "progress": 0,
        "message": "Training queued",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat()
    }
    
    # 背景訓練
    background_tasks.add_task(
        train_lerf_task,
        train_task_id=train_task_id,
        scene_id=scene_id,
        max_iterations=max_iterations
    )
    
    return {
        "train_task_id": train_task_id,
        "status": "started",
        "message": "Training started in background"
    }

async def train_lerf_task(
    train_task_id: str,
    scene_id: str,
    max_iterations: int
):
    """背景任務：訓練 LERF"""
    import subprocess
    
    scene_dir = PROCESSED_DIR / scene_id / "nerfstudio"
    output_dir = MODELS_DIR / scene_id
    
    def update_status(status: str, progress: float, message: str):
        tasks_status[train_task_id].update({
            "status": status,
            "progress": progress,
            "message": message,
            "updated_at": datetime.now().isoformat()
        })
    
    try:
        update_status("processing", 10, "Starting LERF training...")
        
        # 構建訓練命令
        cmd = [
            "ns-train", "lerf",
            "--data", str(scene_dir),
            "--output-dir", str(output_dir),
            "--max-num-iterations", str(max_iterations),
            "--pipeline.datamanager.train-num-rays-per-batch", "4096",  # 減少記憶體
        ]
        
        # 執行訓練
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )
        
        # 監控進度
        for line in process.stdout:
            # 解析 NerfStudio 輸出以更新進度
            if "Step" in line:
                # 嘗試提取迭代次數
                try:
                    parts = line.split("Step")
                    if len(parts) > 1:
                        step = int(parts[1].split()[0].strip(':'))
                        progress = min(90, (step / max_iterations) * 90)
                        update_status("processing", progress, f"Training... Step {step}/{max_iterations}")
                except:
                    pass
        
        process.wait()
        
        if process.returncode == 0:
            update_status("completed", 100, "Training completed successfully")
        else:
            update_status("failed", 0, "Training failed")
            
    except Exception as e:
        update_status("failed", 0, f"Training failed: {str(e)}")

# ============================================================
# 應用已準備好由 Uvicorn 啟動
# ============================================================
# 使用: uvicorn main:app --host 0.0.0.0 --port 8000
