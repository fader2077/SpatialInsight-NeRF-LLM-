"""
COLMAP Processor for Custom Video Data
======================================
處理使用者上傳的手機影片，使用 COLMAP 進行 Structure-from-Motion (SfM)
並轉換為 NerfStudio 格式
"""

import os
import subprocess
import shutil
from pathlib import Path
from typing import Optional
import cv2
from tqdm import tqdm
import json
import numpy as np


class COLMAPProcessor:
    """COLMAP 處理器 - 從影片提取幀並執行 SfM"""
    
    def __init__(self, video_path: str, output_dir: str):
        """
        Args:
            video_path: 輸入影片路徑 (.mp4, .mov, etc.)
            output_dir: 輸出目錄
        """
        self.video_path = Path(video_path)
        self.output_dir = Path(output_dir)
        
        if not self.video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")
        
        self.images_dir = self.output_dir / "images"
        self.colmap_dir = self.output_dir / "colmap"
        
        print(f"✓ COLMAP Processor initialized")
        print(f"  Input: {self.video_path}")
        print(f"  Output: {self.output_dir}")
    
    def extract_frames(
        self, 
        fps: Optional[float] = 2.0,
        max_frames: Optional[int] = 300,
        target_width: int = 1920
    ) -> int:
        """
        從影片提取幀
        
        Args:
            fps: 提取幀率 (None = 全部幀)
            max_frames: 最大幀數
            target_width: 目標寬度 (保持比例)
        
        Returns:
            提取的幀數
        """
        self.images_dir.mkdir(parents=True, exist_ok=True)
        
        # 開啟影片
        cap = cv2.VideoCapture(str(self.video_path))
        
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {self.video_path}")
        
        # 獲取影片資訊
        video_fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / video_fps
        
        print(f"\nVideo Info:")
        print(f"  FPS: {video_fps:.2f}")
        print(f"  Total Frames: {total_frames}")
        print(f"  Duration: {duration:.2f}s")
        
        # 計算採樣間隔
        if fps is not None:
            frame_interval = int(video_fps / fps)
        else:
            frame_interval = 1
        
        print(f"\nExtracting frames:")
        print(f"  Sample every {frame_interval} frames (≈ {fps:.2f} FPS)")
        print(f"  Max frames: {max_frames if max_frames else 'unlimited'}")
        
        frame_count = 0
        extracted_count = 0
        
        pbar = tqdm(total=min(max_frames, total_frames // frame_interval) if max_frames else total_frames // frame_interval)
        
        while cap.isOpened():
            ret, frame = cap.read()
            
            if not ret:
                break
            
            # 檢查是否達到最大幀數
            if max_frames and extracted_count >= max_frames:
                break
            
            # 採樣
            if frame_count % frame_interval == 0:
                # 調整大小
                h, w = frame.shape[:2]
                if w > target_width:
                    scale = target_width / w
                    new_w = target_width
                    new_h = int(h * scale)
                    frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
                
                # 儲存圖像
                output_path = self.images_dir / f"frame_{extracted_count:06d}.jpg"
                cv2.imwrite(str(output_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                
                extracted_count += 1
                pbar.update(1)
            
            frame_count += 1
        
        cap.release()
        pbar.close()
        
        print(f"✓ Extracted {extracted_count} frames to {self.images_dir}")
        
        return extracted_count
    
    def run_colmap_sfm(
        self,
        camera_model: str = "SIMPLE_RADIAL",
        use_gpu: bool = True
    ) -> bool:
        """
        執行 COLMAP Structure-from-Motion
        
        Args:
            camera_model: 相機模型 (SIMPLE_RADIAL, PINHOLE, OPENCV, etc.)
            use_gpu: 是否使用 GPU 加速
        
        Returns:
            是否成功
        """
        self.colmap_dir.mkdir(parents=True, exist_ok=True)
        
        database_path = self.colmap_dir / "database.db"
        sparse_dir = self.colmap_dir / "sparse"
        sparse_dir.mkdir(exist_ok=True)
        
        print(f"\n{'='*60}")
        print(f"Running COLMAP Structure-from-Motion")
        print(f"{'='*60}")
        
        # 1. Feature Extraction
        print("\n[1/4] Feature Extraction...")
        feature_extractor_args = [
            "colmap", "feature_extractor",
            "--database_path", str(database_path),
            "--image_path", str(self.images_dir),
            "--ImageReader.camera_model", camera_model,
            "--ImageReader.single_camera", "1",
            "--SiftExtraction.use_gpu", "1" if use_gpu else "0",
            "--SiftExtraction.max_num_features", "8192",
        ]
        
        result = subprocess.run(feature_extractor_args, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"✗ Feature extraction failed:\n{result.stderr}")
            return False
        print("✓ Feature extraction complete")
        
        # 2. Feature Matching
        print("\n[2/4] Feature Matching...")
        matcher_args = [
            "colmap", "exhaustive_matcher",
            "--database_path", str(database_path),
            "--SiftMatching.use_gpu", "1" if use_gpu else "0",
        ]
        
        result = subprocess.run(matcher_args, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"✗ Feature matching failed:\n{result.stderr}")
            return False
        print("✓ Feature matching complete")
        
        # 3. Sparse Reconstruction (Mapper)
        print("\n[3/4] Sparse Reconstruction...")
        mapper_args = [
            "colmap", "mapper",
            "--database_path", str(database_path),
            "--image_path", str(self.images_dir),
            "--output_path", str(sparse_dir),
            "--Mapper.ba_global_function_tolerance", "0.000001",
        ]
        
        result = subprocess.run(mapper_args, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"✗ Mapper failed:\n{result.stderr}")
            return False
        print("✓ Sparse reconstruction complete")
        
        # 4. Model Converter (to TXT)
        print("\n[4/4] Converting model to text format...")
        model_converter_args = [
            "colmap", "model_converter",
            "--input_path", str(sparse_dir / "0"),
            "--output_path", str(sparse_dir / "0"),
            "--output_type", "TXT",
        ]
        
        result = subprocess.run(model_converter_args, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"⚠ Warning: Model conversion failed (not critical)")
        else:
            print("✓ Model conversion complete")
        
        print(f"\n{'='*60}")
        print(f"✓ COLMAP SfM complete!")
        print(f"{'='*60}")
        
        return True
    
    def convert_to_nerfstudio(self) -> str:
        """
        將 COLMAP 輸出轉換為 NerfStudio 格式
        
        使用 NerfStudio 內建的轉換工具
        
        Returns:
            transforms.json 路徑
        """
        print(f"\nConverting to NerfStudio format...")
        
        # 使用 NerfStudio 的 ns-process-data 工具
        nerfstudio_output = self.output_dir / "nerfstudio"
        
        process_args = [
            "ns-process-data", "images",
            "--data", str(self.images_dir),
            "--output-dir", str(nerfstudio_output),
            "--skip-colmap"  # 我們已經執行過 COLMAP
        ]
        
        # 複製 COLMAP 結果
        colmap_sparse = self.colmap_dir / "sparse" / "0"
        nerfstudio_colmap = nerfstudio_output / "colmap" / "sparse" / "0"
        nerfstudio_colmap.mkdir(parents=True, exist_ok=True)
        
        # 複製所有 COLMAP 檔案
        for file in colmap_sparse.glob("*"):
            shutil.copy(file, nerfstudio_colmap / file.name)
        
        print(f"✓ Conversion complete: {nerfstudio_output}")
        
        return str(nerfstudio_output / "transforms.json")
    
    def process_video(
        self,
        fps: float = 2.0,
        max_frames: int = 300,
        camera_model: str = "SIMPLE_RADIAL",
        use_gpu: bool = True
    ) -> str:
        """
        完整處理流程：提取幀 -> COLMAP -> NerfStudio 格式
        
        Args:
            fps: 提取幀率
            max_frames: 最大幀數
            camera_model: COLMAP 相機模型
            use_gpu: 是否使用 GPU
        
        Returns:
            NerfStudio 格式資料路徑
        """
        # 1. 提取幀
        num_frames = self.extract_frames(fps=fps, max_frames=max_frames)
        
        if num_frames < 10:
            raise ValueError(f"Too few frames extracted: {num_frames}. Need at least 10.")
        
        # 2. 執行 COLMAP
        success = self.run_colmap_sfm(camera_model=camera_model, use_gpu=use_gpu)
        
        if not success:
            raise RuntimeError("COLMAP processing failed")
        
        # 3. 轉換為 NerfStudio 格式
        nerfstudio_path = self.convert_to_nerfstudio()
        
        print(f"\n{'='*60}")
        print(f"✓ Processing complete!")
        print(f"{'='*60}")
        print(f"\nOutput: {self.output_dir}")
        print(f"\nNext steps:")
        print(f"  ns-train lerf --data {self.output_dir}")
        
        return nerfstudio_path


def process_video_simple(video_path: str, output_dir: str) -> str:
    """
    簡化的影片處理介面
    
    Args:
        video_path: 影片路徑
        output_dir: 輸出目錄
    
    Returns:
        處理後的資料路徑
    """
    processor = COLMAPProcessor(video_path, output_dir)
    return processor.process_video()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="COLMAP Video Processor")
    parser.add_argument("--input", type=str, required=True,
                       help="輸入影片路徑")
    parser.add_argument("--output", type=str, default="./data/processed",
                       help="輸出目錄")
    parser.add_argument("--fps", type=float, default=2.0,
                       help="提取幀率")
    parser.add_argument("--max_frames", type=int, default=300,
                       help="最大幀數")
    parser.add_argument("--camera_model", type=str, default="SIMPLE_RADIAL",
                       choices=["SIMPLE_PINHOLE", "PINHOLE", "SIMPLE_RADIAL", "RADIAL", "OPENCV"],
                       help="COLMAP 相機模型")
    parser.add_argument("--no_gpu", action="store_true",
                       help="不使用 GPU")
    
    args = parser.parse_args()
    
    # 執行處理
    processor = COLMAPProcessor(args.input, args.output)
    result = processor.process_video(
        fps=args.fps,
        max_frames=args.max_frames,
        camera_model=args.camera_model,
        use_gpu=not args.no_gpu
    )
    
    print(f"\n✓ Success! Data ready for training: {result}")
