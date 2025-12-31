# ============================================================
# SpatialInsight Environment Setup Script (Windows PowerShell)
# ============================================================
# 此腳本將自動安裝所有必要的依賴項目
# 執行前請確保已安裝：
# - Python 3.10+ 
# - CUDA 11.8+ (NVIDIA GPU)
# - Git
# - Node.js 18+
# ============================================================

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  SpatialInsight Environment Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 檢查管理員權限
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host "警告: 建議以管理員身份運行此腳本" -ForegroundColor Yellow
}

# 設定錯誤處理
$ErrorActionPreference = "Stop"

# ============================================================
# 1. 檢查 Python 版本
# ============================================================
Write-Host "[1/10] 檢查 Python 版本..." -ForegroundColor Green
try {
    $pythonVersion = python --version 2>&1
    Write-Host "  ✓ Python 已安裝: $pythonVersion" -ForegroundColor Gray
    
    # 檢查版本是否 >= 3.10
    $versionMatch = $pythonVersion -match "Python (\d+)\.(\d+)"
    if ($versionMatch) {
        $major = [int]$Matches[1]
        $minor = [int]$Matches[2]
        if ($major -lt 3 -or ($major -eq 3 -and $minor -lt 10)) {
            Write-Host "  ✗ 錯誤: 需要 Python 3.10 或更高版本" -ForegroundColor Red
            exit 1
        }
    }
} catch {
    Write-Host "  ✗ Python 未安裝，請先安裝 Python 3.10+" -ForegroundColor Red
    exit 1
}

# ============================================================
# 2. 檢查 CUDA
# ============================================================
Write-Host "[2/10] 檢查 CUDA 安裝..." -ForegroundColor Green
try {
    $cudaVersion = nvcc --version 2>&1 | Select-String -Pattern "release (\d+\.\d+)"
    if ($cudaVersion) {
        Write-Host "  ✓ CUDA 已安裝: $($cudaVersion.Matches.Groups[1].Value)" -ForegroundColor Gray
    } else {
        Write-Host "  ! 警告: 未檢測到 CUDA，將使用 CPU 模式（性能較差）" -ForegroundColor Yellow
    }
} catch {
    Write-Host "  ! 警告: CUDA 未正確安裝" -ForegroundColor Yellow
}

# ============================================================
# 3. 建立虛擬環境
# ============================================================
Write-Host "[3/10] 建立 Python 虛擬環境..." -ForegroundColor Green
$venvPath = ".\venv"
if (Test-Path $venvPath) {
    Write-Host "  ! 虛擬環境已存在，將使用現有環境" -ForegroundColor Yellow
} else {
    python -m venv $venvPath
    Write-Host "  ✓ 虛擬環境已建立" -ForegroundColor Gray
}

# 啟動虛擬環境
& "$venvPath\Scripts\Activate.ps1"
Write-Host "  ✓ 虛擬環境已啟動" -ForegroundColor Gray

# ============================================================
# 4. 升級 pip
# ============================================================
Write-Host "[4/10] 升級 pip..." -ForegroundColor Green
python -m pip install --upgrade pip
Write-Host "  ✓ pip 已升級" -ForegroundColor Gray

# ============================================================
# 5. 安裝 PyTorch (CUDA 11.8)
# ============================================================
Write-Host "[5/10] 安裝 PyTorch (這可能需要幾分鐘)..." -ForegroundColor Green
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
Write-Host "  ✓ PyTorch 安裝完成" -ForegroundColor Gray

# ============================================================
# 6. 安裝 NerfStudio
# ============================================================
Write-Host "[6/10] 安裝 NerfStudio..." -ForegroundColor Green
pip install nerfstudio
Write-Host "  ✓ NerfStudio 安裝完成" -ForegroundColor Gray

# ============================================================
# 7. 安裝 COLMAP (透過 conda 或預編譯版本)
# ============================================================
Write-Host "[7/10] 檢查 COLMAP..." -ForegroundColor Green
try {
    $colmapVersion = colmap --version 2>&1
    Write-Host "  ✓ COLMAP 已安裝" -ForegroundColor Gray
} catch {
    Write-Host "  ! COLMAP 未安裝" -ForegroundColor Yellow
    Write-Host "    請手動下載：https://github.com/colmap/colmap/releases" -ForegroundColor Yellow
    Write-Host "    或使用 conda: conda install -c conda-forge colmap" -ForegroundColor Yellow
}

# ============================================================
# 8. 安裝 Ollama
# ============================================================
Write-Host "[8/10] 檢查 Ollama..." -ForegroundColor Green
try {
    $ollamaVersion = ollama --version 2>&1
    Write-Host "  ✓ Ollama 已安裝: $ollamaVersion" -ForegroundColor Gray
} catch {
    Write-Host "  ! Ollama 未安裝，正在下載安裝程式..." -ForegroundColor Yellow
    
    # 下載 Ollama Windows 安裝程式
    $ollamaInstaller = "$env:TEMP\OllamaSetup.exe"
    Invoke-WebRequest -Uri "https://ollama.com/download/windows" -OutFile $ollamaInstaller
    
    Write-Host "  請執行安裝程式: $ollamaInstaller" -ForegroundColor Yellow
    Write-Host "  安裝完成後，請重新執行此腳本" -ForegroundColor Yellow
    
    # 開啟安裝程式
    Start-Process $ollamaInstaller
    exit 0
}

# ============================================================
# 9. 安裝 Python 依賴套件
# ============================================================
Write-Host "[9/10] 安裝 Python 依賴套件..." -ForegroundColor Green

# 建立 requirements.txt
$requirements = @"
# Core Deep Learning
torch>=2.0.0
torchvision>=0.15.0
torchaudio>=2.0.0

# NerfStudio & 3D Vision
nerfstudio>=1.0.0
open3d>=0.17.0
trimesh>=3.23.0
plyfile>=1.0.0

# CLIP & Language Models
transformers>=4.35.0
clip @ git+https://github.com/openai/CLIP.git
sentence-transformers>=2.2.0

# Computer Vision
opencv-python>=4.8.0
imageio>=2.31.0
imageio-ffmpeg>=0.4.9
Pillow>=10.0.0

# Backend
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
python-multipart>=0.0.6
aiofiles>=23.2.0
pydantic>=2.4.0

# Ollama Interface
requests>=2.31.0
httpx>=0.25.0
langchain>=0.1.0
langchain-community>=0.0.10

# Data Processing
numpy>=1.24.0
scipy>=1.11.0
pandas>=2.1.0
h5py>=3.9.0

# Utilities
tqdm>=4.66.0
pyyaml>=6.0.1
python-dotenv>=1.0.0
typer>=0.9.0
rich>=13.6.0

# Testing
pytest>=7.4.0
pytest-asyncio>=0.21.0
"@

Set-Content -Path ".\backend\requirements.txt" -Value $requirements -Force
pip install -r .\backend\requirements.txt
Write-Host "  ✓ Python 依賴套件安裝完成" -ForegroundColor Gray

# ============================================================
# 10. 下載 LLaVA 模型
# ============================================================
Write-Host "[10/10] 下載 LLaVA 模型..." -ForegroundColor Green
Write-Host "  這將下載約 7GB 的模型檔案，請耐心等待..." -ForegroundColor Yellow

# 啟動 Ollama 服務（背景運行）
$ollamaProcess = Start-Process ollama -ArgumentList "serve" -PassThru -WindowStyle Hidden

# 等待服務啟動
Start-Sleep -Seconds 5

# 下載模型
Write-Host "  正在下載 llava:7b (4-bit 量化版本)..." -ForegroundColor Gray
ollama pull llava:7b-q4_0

Write-Host "  ✓ LLaVA 模型下載完成" -ForegroundColor Gray

# ============================================================
# 建立資料夾結構
# ============================================================
Write-Host "`n建立專案資料夾結構..." -ForegroundColor Green
$folders = @(
    ".\data\scannet",
    ".\data\custom",
    ".\data\processed",
    ".\models\clip",
    ".\models\outputs",
    ".\backend\models",
    ".\backend\services",
    ".\backend\utils",
    ".\configs"
)

foreach ($folder in $folders) {
    if (-not (Test-Path $folder)) {
        New-Item -ItemType Directory -Path $folder -Force | Out-Null
        Write-Host "  ✓ 建立: $folder" -ForegroundColor Gray
    }
}

# ============================================================
# 安裝 Node.js 依賴 (Frontend)
# ============================================================
Write-Host "`n安裝前端依賴..." -ForegroundColor Green
if (Test-Path ".\frontend\package.json") {
    Set-Location .\frontend
    npm install
    Set-Location ..
    Write-Host "  ✓ 前端依賴安裝完成" -ForegroundColor Gray
} else {
    Write-Host "  ! package.json 尚未建立，請稍後執行 npm install" -ForegroundColor Yellow
}

# ============================================================
# 驗證安裝
# ============================================================
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  安裝驗證" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`n測試 PyTorch CUDA..." -ForegroundColor Green
python -c "import torch; print(f'  ✓ PyTorch: {torch.__version__}'); print(f'  ✓ CUDA Available: {torch.cuda.is_available()}'); print(f'  ✓ CUDA Device: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"N/A\"}')"

Write-Host "`n測試 NerfStudio..." -ForegroundColor Green
ns-train --help | Select-Object -First 1

Write-Host "`n測試 Ollama..." -ForegroundColor Green
ollama list

# ============================================================
# 完成
# ============================================================
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  安裝完成！" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`n下一步操作：" -ForegroundColor Green
Write-Host "  1. 啟動 Ollama 服務: ollama serve" -ForegroundColor White
Write-Host "  2. 下載測試資料: python .\scripts\download_scannet.py" -ForegroundColor White
Write-Host "  3. 啟動後端: cd backend; uvicorn main:app --reload" -ForegroundColor White
Write-Host "  4. 啟動前端: cd frontend; npm run dev" -ForegroundColor White
Write-Host ""
Write-Host "詳細文檔請參考 README.md" -ForegroundColor Gray

# 停止 Ollama 背景服務（如果是我們啟動的）
if ($ollamaProcess -and !$ollamaProcess.HasExited) {
    Stop-Process -Id $ollamaProcess.Id -Force
}

Write-Host "`n✓ 環境設定完成！" -ForegroundColor Green
