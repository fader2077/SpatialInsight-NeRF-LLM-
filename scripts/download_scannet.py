"""
ScanNet Dataset Loader for NerfStudio
=====================================
This module handles loading ScanNet v2 dataset and converting it to NerfStudio format.

ScanNet Structure:
  scans/
    scene0000_00/
      ├── scene0000_00.sens (raw sensor data)
      ├── scene0000_00_vh_clean_2.ply (mesh)
      ├── color/ (RGB images)
      ├── depth/ (depth maps)
      ├── pose/ (camera poses)
      └── intrinsic/ (camera intrinsics)
"""

import os
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np
from PIL import Image
import cv2
from tqdm import tqdm
import struct
import zlib


class ScanNetDataset:
    """ScanNet v2 資料集載入器"""
    
    def __init__(self, scannet_root: str, scene_id: str):
        """
        Args:
            scannet_root: ScanNet 資料集根目錄
            scene_id: 場景 ID (例如: 'scene0000_00')
        """
        self.scannet_root = Path(scannet_root)
        self.scene_id = scene_id
        self.scene_path = self.scannet_root / "scans" / scene_id
        
        if not self.scene_path.exists():
            raise FileNotFoundError(f"Scene not found: {self.scene_path}")
        
        print(f"✓ Loaded ScanNet scene: {scene_id}")
    
    def extract_sens_data(self, output_dir: str) -> None:
        """
        從 .sens 檔案提取 RGB 圖像、深度圖和相機位姿
        
        .sens format reference:
        https://github.com/ScanNet/ScanNet/tree/master/SensReader
        """
        sens_file = self.scene_path / f"{self.scene_id}.sens"
        
        if not sens_file.exists():
            print(f"⚠ Warning: .sens file not found, will use existing extracted data")
            return
        
        output_path = Path(output_dir)
        color_dir = output_path / "color"
        depth_dir = output_path / "depth"
        pose_dir = output_path / "pose"
        
        color_dir.mkdir(parents=True, exist_ok=True)
        depth_dir.mkdir(parents=True, exist_ok=True)
        pose_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"Extracting .sens file: {sens_file}")
        
        with open(sens_file, 'rb') as f:
            # 讀取 header
            version = struct.unpack('I', f.read(4))[0]
            
            # 讀取相機參數
            f.read(8)  # strlen_sensor_name, sensor_name
            
            intrinsics = {}
            intrinsics['width'] = struct.unpack('I', f.read(4))[0]
            intrinsics['height'] = struct.unpack('I', f.read(4))[0]
            intrinsics['fx'] = struct.unpack('d', f.read(8))[0]
            intrinsics['fy'] = struct.unpack('d', f.read(8))[0]
            intrinsics['cx'] = struct.unpack('d', f.read(8))[0]
            intrinsics['cy'] = struct.unpack('d', f.read(8))[0]
            
            # 儲存內參
            with open(output_path / "intrinsics.json", 'w') as out:
                json.dump(intrinsics, out, indent=2)
            
            # 讀取幀數
            num_frames = struct.unpack('Q', f.read(8))[0]
            
            print(f"  Total frames: {num_frames}")
            print(f"  Resolution: {intrinsics['width']}x{intrinsics['height']}")
            
            # 提取每一幀
            for i in tqdm(range(num_frames), desc="Extracting frames"):
                # 讀取相機位姿 (4x4 matrix)
                pose = np.array(struct.unpack('f'*16, f.read(64))).reshape(4, 4)
                
                # 儲存位姿
                np.savetxt(pose_dir / f"{i:06d}.txt", pose)
                
                # 讀取 RGB 圖像
                color_size = struct.unpack('Q', f.read(8))[0]
                color_data = f.read(color_size)
                
                # 解壓縮並儲存
                color_img = Image.open(io.BytesIO(color_data))
                color_img.save(color_dir / f"{i:06d}.jpg")
                
                # 讀取深度圖
                depth_size = struct.unpack('Q', f.read(8))[0]
                depth_data = f.read(depth_size)
                
                # 解壓縮深度圖 (16-bit PNG)
                depth_img = Image.open(io.BytesIO(depth_data))
                depth_img.save(depth_dir / f"{i:06d}.png")
        
        print(f"✓ Extraction complete: {output_path}")
    
    def load_existing_data(self) -> Tuple[List[str], List[str], List[np.ndarray]]:
        """
        載入已提取的 RGB、深度和位姿資料
        
        Returns:
            color_files: RGB 圖像路徑列表
            depth_files: 深度圖路徑列表
            poses: 相機位姿矩陣列表 (4x4)
        """
        color_dir = self.scene_path / "color"
        depth_dir = self.scene_path / "depth"
        pose_dir = self.scene_path / "pose"
        
        # 獲取所有檔案
        color_files = sorted(color_dir.glob("*.jpg"))
        depth_files = sorted(depth_dir.glob("*.png"))
        pose_files = sorted(pose_dir.glob("*.txt"))
        
        if len(color_files) == 0:
            raise FileNotFoundError(f"No color images found in {color_dir}")
        
        # 載入位姿
        poses = []
        for pose_file in pose_files:
            pose = np.loadtxt(pose_file)
            poses.append(pose)
        
        print(f"✓ Loaded {len(color_files)} frames")
        
        return [str(f) for f in color_files], [str(f) for f in depth_files], poses
    
    def convert_to_nerfstudio(
        self, 
        output_dir: str,
        downsample_factor: int = 4,
        max_frames: Optional[int] = None
    ) -> str:
        """
        將 ScanNet 資料轉換為 NerfStudio 格式
        
        Args:
            output_dir: 輸出目錄
            downsample_factor: 圖像降採樣倍率 (減少記憶體使用)
            max_frames: 最大幀數 (None = 全部)
        
        Returns:
            transforms.json 路徑
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # 載入資料
        color_files, depth_files, poses = self.load_existing_data()
        
        # 限制幀數
        if max_frames:
            color_files = color_files[:max_frames]
            depth_files = depth_files[:max_frames]
            poses = poses[:max_frames]
        
        # 載入內參
        intrinsics_file = self.scene_path / "intrinsics" / "intrinsic_depth.txt"
        if intrinsics_file.exists():
            intrinsics = np.loadtxt(intrinsics_file)
            fx, fy = intrinsics[0, 0], intrinsics[1, 1]
            cx, cy = intrinsics[0, 2], intrinsics[1, 2]
        else:
            # 使用預設值 (ScanNet 標準)
            fx, fy = 577.87, 577.87
            cx, cy = 319.5, 239.5
        
        # 讀取第一張圖像以獲取解析度
        first_img = Image.open(color_files[0])
        orig_w, orig_h = first_img.size
        
        # 調整內參
        new_w = orig_w // downsample_factor
        new_h = orig_h // downsample_factor
        fx_new = fx / downsample_factor
        fy_new = fy / downsample_factor
        cx_new = cx / downsample_factor
        cy_new = cy / downsample_factor
        
        # 建立 NerfStudio transforms.json
        transforms = {
            "camera_model": "OPENCV",
            "fl_x": fx_new,
            "fl_y": fy_new,
            "cx": cx_new,
            "cy": cy_new,
            "w": new_w,
            "h": new_h,
            "frames": []
        }
        
        # 建立 images 目錄
        images_dir = output_path / "images"
        images_dir.mkdir(exist_ok=True)
        
        print(f"Converting to NerfStudio format...")
        print(f"  Downsample: {downsample_factor}x ({orig_w}x{orig_h} -> {new_w}x{new_h})")
        print(f"  Frames: {len(color_files)}")
        
        for idx, (color_file, pose) in enumerate(tqdm(
            zip(color_files, poses), 
            total=len(color_files),
            desc="Processing frames"
        )):
            # 讀取並縮放圖像
            img = Image.open(color_file)
            img_resized = img.resize((new_w, new_h), Image.LANCZOS)
            
            # 儲存圖像
            output_img_path = images_dir / f"frame_{idx:06d}.jpg"
            img_resized.save(output_img_path, quality=95)
            
            # 轉換位姿矩陣 (ScanNet -> NerfStudio)
            # NerfStudio 使用 OpenGL 座標系統
            transform_matrix = pose.tolist()
            
            transforms["frames"].append({
                "file_path": f"images/frame_{idx:06d}.jpg",
                "transform_matrix": transform_matrix
            })
        
        # 儲存 transforms.json
        transforms_file = output_path / "transforms.json"
        with open(transforms_file, 'w') as f:
            json.dump(transforms, f, indent=2)
        
        print(f"✓ Conversion complete: {transforms_file}")
        
        return str(transforms_file)


def download_scannet_scene(scene_id: str, output_dir: str) -> None:
    """
    下載指定的 ScanNet 場景
    
    注意：需要先在 ScanNet 官網註冊並取得存取權限
    https://github.com/ScanNet/ScanNet
    
    Args:
        scene_id: 場景 ID (例如: 'scene0000_00')
        output_dir: 輸出目錄
    """
    print(f"Downloading ScanNet scene: {scene_id}")
    print(f"請使用官方下載腳本:")
    print(f"  python download-scannet.py -o {output_dir} --id {scene_id}")
    print(f"")
    print(f"取得下載腳本:")
    print(f"  https://github.com/ScanNet/ScanNet")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="ScanNet Dataset Loader")
    parser.add_argument("--scannet_root", type=str, default="./data/scannet",
                       help="ScanNet 資料集根目錄")
    parser.add_argument("--scene", type=str, default="scene0000_00",
                       help="場景 ID")
    parser.add_argument("--output", type=str, default="./data/processed",
                       help="輸出目錄")
    parser.add_argument("--downsample", type=int, default=4,
                       help="圖像降採樣倍率")
    parser.add_argument("--max_frames", type=int, default=None,
                       help="最大幀數")
    parser.add_argument("--download", action="store_true",
                       help="下載場景")
    
    args = parser.parse_args()
    
    if args.download:
        download_scannet_scene(args.scene, args.scannet_root)
    else:
        # 載入並轉換資料集
        dataset = ScanNetDataset(args.scannet_root, args.scene)
        
        output_scene_dir = os.path.join(args.output, args.scene)
        transforms_path = dataset.convert_to_nerfstudio(
            output_scene_dir,
            downsample_factor=args.downsample,
            max_frames=args.max_frames
        )
        
        print(f"\n✓ 完成！使用以下指令訓練:")
        print(f"  ns-train lerf --data {output_scene_dir}")
