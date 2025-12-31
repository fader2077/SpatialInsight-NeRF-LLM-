"""
LERF Training Script with GPU Memory Optimization
=================================================
使用 NerfStudio 訓練 LERF (Language Embedded Radiance Fields) 模型
包含 GPU 記憶體管理以避免 OOM
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path
import torch
import yaml


def check_gpu_memory():
    """檢查 GPU 記憶體狀態"""
    if not torch.cuda.is_available():
        print("⚠ Warning: CUDA not available, training will be slow")
        return 0
    
    gpu_mem = torch.cuda.get_device_properties(0).total_memory / 1024**3
    print(f"✓ GPU: {torch.cuda.get_device_name(0)}")
    print(f"✓ Total Memory: {gpu_mem:.2f} GB")
    
    # 檢查可用記憶體
    torch.cuda.empty_cache()
    allocated = torch.cuda.memory_allocated(0) / 1024**3
    reserved = torch.cuda.memory_reserved(0) / 1024**3
    free = gpu_mem - reserved
    
    print(f"  Allocated: {allocated:.2f} GB")
    print(f"  Reserved: {reserved:.2f} GB")
    print(f"  Free: {free:.2f} GB")
    
    return free


def get_optimal_batch_size(gpu_memory_gb: float) -> int:
    """根據 GPU 記憶體計算最佳批次大小"""
    if gpu_memory_gb < 8:
        return 2048  # 6GB 顯卡
    elif gpu_memory_gb < 12:
        return 4096  # 8-10GB 顯卡
    elif gpu_memory_gb < 20:
        return 8192  # 12-16GB 顯卡
    else:
        return 16384  # 24GB+ 顯卡


def create_lerf_config(
    data_path: str,
    output_dir: str,
    gpu_memory_gb: float,
    max_iterations: int = 30000
) -> str:
    """
    建立 LERF 訓練配置
    
    Args:
        data_path: 資料路徑
        output_dir: 輸出目錄
        gpu_memory_gb: 可用 GPU 記憶體 (GB)
        max_iterations: 最大迭代次數
    
    Returns:
        配置檔案路徑
    """
    batch_size = get_optimal_batch_size(gpu_memory_gb)
    
    config = {
        "method_name": "lerf",
        "data": str(data_path),
        "output_dir": str(output_dir),
        "max_num_iterations": max_iterations,
        
        "pipeline": {
            "datamanager": {
                "_target": "nerfstudio.data.datamanagers.base_datamanager.VanillaDataManager",
                "train_num_rays_per_batch": batch_size,
                "eval_num_rays_per_batch": batch_size // 2,
                "camera_optimizer": {
                    "mode": "SO3xR3"
                }
            },
            
            "model": {
                "_target": "nerfstudio.models.lerf.LERFModel",
                "num_nerf_samples_per_ray": 48 if gpu_memory_gb < 12 else 64,
                "num_proposal_samples_per_ray": 128 if gpu_memory_gb < 12 else 256,
                
                # CLIP Configuration
                "clip_model_type": "ViT-B/16",  # 開源 CLIP
                "clip_n_dims": 512,
                
                # Language Field
                "lerf_n_samples": 24,
                "hashgrid_levels": 4,
                "hashgrid_resolutions": [32, 64, 128, 256],
                
                # Memory Optimization
                "use_average_appearance_embedding": True,
            }
        },
        
        # Training Configuration
        "optimizers": {
            "proposal_networks": {
                "optimizer": {
                    "_target": "torch.optim.Adam",
                    "lr": 1e-2,
                    "eps": 1e-15
                }
            },
            "fields": {
                "optimizer": {
                    "_target": "torch.optim.Adam",
                    "lr": 1e-2,
                    "eps": 1e-15
                }
            }
        },
        
        "viewer": {
            "quit_on_train_completion": False,
            "websocket_port": 7007,
        },
        
        "logging": {
            "steps_per_log": 100,
            "steps_per_test": 500,
        }
    }
    
    # 儲存配置
    config_path = Path(output_dir) / "lerf_config.yml"
    config_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(config_path, 'w') as f:
        yaml.dump(config, f, default_flow_style=False)
    
    print(f"\n✓ Configuration saved: {config_path}")
    print(f"  Batch size: {batch_size}")
    print(f"  Max iterations: {max_iterations}")
    
    return str(config_path)


def train_lerf(
    data_path: str,
    output_dir: str,
    max_iterations: int = 30000,
    experiment_name: str = "lerf",
    use_viewer: bool = False,
    resume: bool = False
):
    """
    訓練 LERF 模型
    
    Args:
        data_path: NerfStudio 格式的資料路徑
        output_dir: 輸出目錄
        max_iterations: 最大迭代次數
        experiment_name: 實驗名稱
        use_viewer: 是否啟用即時檢視器
        resume: 是否從檢查點恢復
    """
    print("\n" + "="*60)
    print("  Training LERF Model")
    print("="*60)
    
    # 檢查資料
    data_path = Path(data_path)
    if not data_path.exists():
        raise FileNotFoundError(f"Data not found: {data_path}")
    
    transforms_file = data_path / "transforms.json"
    if not transforms_file.exists():
        print("⚠ Warning: transforms.json not found")
    
    # 檢查 GPU
    gpu_memory = check_gpu_memory()
    
    if gpu_memory < 6:
        print("\n⚠ Warning: Low GPU memory detected!")
        print("  Training may fail or be very slow.")
        print("  Consider reducing max_iterations or using a smaller model.")
        response = input("\nContinue anyway? (y/n): ")
        if response.lower() != 'y':
            return
    
    # 建立輸出目錄
    output_path = Path(output_dir) / experiment_name
    output_path.mkdir(parents=True, exist_ok=True)
    
    # 建立配置
    # config_path = create_lerf_config(
    #     data_path=str(data_path),
    #     output_dir=str(output_path),
    #     gpu_memory_gb=gpu_memory,
    #     max_iterations=max_iterations
    # )
    
    # 構建訓練命令
    cmd = [
        "ns-train", "lerf",
        "--data", str(data_path),
        "--output-dir", str(output_path),
        "--max-num-iterations", str(max_iterations),
        "--experiment-name", experiment_name,
    ]
    
    # 記憶體最佳化參數
    batch_size = get_optimal_batch_size(gpu_memory)
    cmd.extend([
        "--pipeline.datamanager.train-num-rays-per-batch", str(batch_size),
        "--pipeline.datamanager.eval-num-rays-per-batch", str(batch_size // 2),
    ])
    
    if gpu_memory < 12:
        # 低記憶體設定
        cmd.extend([
            "--pipeline.model.num-nerf-samples-per-ray", "48",
            "--pipeline.model.num-proposal-samples-per-ray", "128",
        ])
    
    if not use_viewer:
        cmd.append("--viewer.quit-on-train-completion")
    
    if resume:
        # 查找最新的檢查點
        checkpoint_dir = output_path / "nerfstudio_models"
        if checkpoint_dir.exists():
            checkpoints = list(checkpoint_dir.glob("*.ckpt"))
            if checkpoints:
                latest_ckpt = max(checkpoints, key=lambda p: p.stat().st_mtime)
                cmd.extend(["--load-checkpoint", str(latest_ckpt)])
                print(f"✓ Resuming from checkpoint: {latest_ckpt}")
    
    # 顯示訓練資訊
    print(f"\nTraining Configuration:")
    print(f"  Data: {data_path}")
    print(f"  Output: {output_path}")
    print(f"  Iterations: {max_iterations}")
    print(f"  Batch Size: {batch_size}")
    print(f"  Viewer: {'Enabled' if use_viewer else 'Disabled'}")
    print(f"\nCommand:")
    print(f"  {' '.join(cmd)}")
    print("\n" + "="*60 + "\n")
    
    # 執行訓練
    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )
        
        # 即時輸出
        for line in process.stdout:
            print(line, end='')
        
        process.wait()
        
        if process.returncode == 0:
            print("\n" + "="*60)
            print("✓ Training completed successfully!")
            print("="*60)
            print(f"\nModel saved to: {output_path}")
            print(f"\nTo visualize:")
            print(f"  ns-viewer --load-config {output_path / 'config.yml'}")
        else:
            print("\n✗ Training failed!")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n⚠ Training interrupted by user")
        process.terminate()
        sys.exit(1)
    
    except Exception as e:
        print(f"\n✗ Training error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train LERF Model with Memory Optimization")
    
    parser.add_argument("--data", type=str, required=True,
                       help="Path to processed data (NerfStudio format)")
    parser.add_argument("--output", type=str, default="./models/outputs",
                       help="Output directory")
    parser.add_argument("--experiment", type=str, default="lerf",
                       help="Experiment name")
    parser.add_argument("--iterations", type=int, default=30000,
                       help="Maximum training iterations")
    parser.add_argument("--viewer", action="store_true",
                       help="Enable real-time viewer")
    parser.add_argument("--resume", action="store_true",
                       help="Resume from checkpoint")
    parser.add_argument("--gpus", type=int, default=1,
                       help="Number of GPUs to use")
    
    args = parser.parse_args()
    
    # 設定 CUDA 可見裝置
    if args.gpus == 1:
        os.environ["CUDA_VISIBLE_DEVICES"] = "0"
    
    # 開始訓練
    train_lerf(
        data_path=args.data,
        output_dir=args.output,
        max_iterations=args.iterations,
        experiment_name=args.experiment,
        use_viewer=args.viewer,
        resume=args.resume
    )
