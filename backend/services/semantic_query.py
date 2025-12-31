"""
Semantic 3D Query System
========================
基於 LERF (Language Embedded Radiance Fields) 的 3D 語意查詢系統
支援文字提示查詢 3D 物件位置並生成俯視圖
"""

import torch
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
import json
from dataclasses import dataclass
import clip
from PIL import Image
import open3d as o3d


@dataclass
class QueryResult:
    """3D 語意查詢結果"""
    text_query: str
    coordinates: np.ndarray  # (N, 3) XYZ coordinates
    relevance_scores: np.ndarray  # (N,) relevance scores
    bounding_box: Optional[Dict[str, np.ndarray]] = None  # min/max coordinates
    mask_2d: Optional[np.ndarray] = None  # 2D rendering mask


class SemanticQuery:
    """
    3D 語意查詢系統
    
    整合 NerfStudio LERF 模型進行語言引導的 3D 查詢
    """
    
    def __init__(
        self,
        model_path: str,
        device: str = "cuda" if torch.cuda.is_available() else "cpu"
    ):
        """
        Args:
            model_path: 訓練好的 LERF 模型路徑
            device: 運算裝置
        """
        self.model_path = Path(model_path)
        self.device = device
        
        # 載入 CLIP 模型 (用於文字編碼)
        self.clip_model, self.clip_preprocess = clip.load("ViT-B/16", device=device)
        
        print(f"✓ Semantic Query System initialized")
        print(f"  Model: {model_path}")
        print(f"  Device: {device}")
        print(f"  CLIP: ViT-B/16")
        
        # 載入場景資訊
        self._load_scene_info()
    
    def _load_scene_info(self) -> None:
        """載入場景資訊 (transforms, camera parameters)"""
        config_path = self.model_path / "config.yml"
        
        if config_path.exists():
            import yaml
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
            print(f"  ✓ Loaded config: {config_path}")
        else:
            print(f"  ⚠ Config not found, using defaults")
            self.config = {}
    
    def encode_text(self, text: str) -> torch.Tensor:
        """
        使用 CLIP 編碼文字查詢
        
        Args:
            text: 查詢文字 (例如: "chair", "table near window")
        
        Returns:
            文字特徵向量 (512-dim)
        """
        text_tokens = clip.tokenize([text]).to(self.device)
        
        with torch.no_grad():
            text_features = self.clip_model.encode_text(text_tokens)
            text_features = text_features / text_features.norm(dim=-1, keepdim=True)
        
        return text_features
    
    def query_3d_semantic(
        self,
        text_prompt: str,
        threshold: float = 0.5,
        top_k: Optional[int] = None
    ) -> QueryResult:
        """
        查詢 3D 場景中與文字提示相關的位置
        
        Args:
            text_prompt: 文字查詢 (例如: "chair")
            threshold: 相關性閾值 (0-1)
            top_k: 返回前 k 個最相關的點
        
        Returns:
            QueryResult 物件
        """
        print(f"\nQuerying 3D semantic: '{text_prompt}'")
        
        # 編碼文字
        text_features = self.encode_text(text_prompt)
        
        # 載入 LERF 語意場 (從 NerfStudio 輸出)
        # 這裡需要整合實際的 LERF 模型
        # 為了示範，我們使用模擬資料
        
        # TODO: 整合真實的 LERF 模型
        # from nerfstudio.models.lerf import LERFModel
        # relevance_map = self.lerf_model.query(text_features)
        
        # 模擬查詢結果 (實際應該從 LERF 模型取得)
        coordinates, scores = self._simulate_query(text_prompt, threshold)
        
        if top_k:
            # 選擇前 k 個最相關的點
            top_indices = np.argsort(scores)[-top_k:]
            coordinates = coordinates[top_indices]
            scores = scores[top_indices]
        
        # 計算 bounding box
        if len(coordinates) > 0:
            bbox = {
                "min": coordinates.min(axis=0),
                "max": coordinates.max(axis=0),
                "center": coordinates.mean(axis=0)
            }
        else:
            bbox = None
        
        result = QueryResult(
            text_query=text_prompt,
            coordinates=coordinates,
            relevance_scores=scores,
            bounding_box=bbox
        )
        
        print(f"  ✓ Found {len(coordinates)} relevant points")
        if bbox:
            print(f"  Center: {bbox['center']}")
        
        return result
    
    def _simulate_query(
        self,
        text_prompt: str,
        threshold: float
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        模擬 3D 語意查詢 (用於測試)
        
        實際實作中應該調用 LERF 模型
        """
        # 生成模擬的 3D 點雲
        num_points = 1000
        coordinates = np.random.randn(num_points, 3) * 2.0
        
        # 模擬相關性分數
        scores = np.random.rand(num_points)
        
        # 根據文字提示調整分數 (簡化模擬)
        if "chair" in text_prompt.lower():
            # 假設椅子在某個區域
            mask = (coordinates[:, 0] > -1) & (coordinates[:, 0] < 1)
            scores[mask] += 0.3
        
        # 應用閾值
        valid_mask = scores > threshold
        coordinates = coordinates[valid_mask]
        scores = scores[valid_mask]
        
        return coordinates, scores
    
    def render_topdown_view(
        self,
        height: float = 5.0,
        resolution: Tuple[int, int] = (512, 512),
        fov: float = 60.0,
        highlight_query: Optional[str] = None
    ) -> np.ndarray:
        """
        生成俯視圖
        
        Args:
            height: 相機高度 (米)
            resolution: 圖像解析度 (width, height)
            fov: 視野角度 (度)
            highlight_query: 要高亮顯示的語意查詢
        
        Returns:
            渲染的俯視圖圖像 (RGB, uint8)
        """
        print(f"\nRendering top-down view at height {height}m")
        
        # TODO: 整合 NerfStudio 渲染管線
        # from nerfstudio.cameras.cameras import Cameras
        # camera = self._create_topdown_camera(height, resolution, fov)
        # rendered = self.pipeline.model.get_outputs_for_camera(camera)
        
        # 模擬渲染 (實際應該從 NerfStudio 取得)
        topdown_image = self._simulate_render(resolution, highlight_query)
        
        print(f"  ✓ Rendered {resolution[0]}x{resolution[1]} image")
        
        return topdown_image
    
    def _simulate_render(
        self,
        resolution: Tuple[int, int],
        highlight_query: Optional[str] = None
    ) -> np.ndarray:
        """模擬渲染俯視圖"""
        width, height = resolution
        
        # 建立空白圖像
        image = np.ones((height, width, 3), dtype=np.uint8) * 240
        
        # 繪製網格
        grid_size = 50
        for i in range(0, width, grid_size):
            image[:, i, :] = 200
        for i in range(0, height, grid_size):
            image[i, :, :] = 200
        
        # 如果有查詢，高亮顯示
        if highlight_query:
            result = self.query_3d_semantic(highlight_query, threshold=0.6)
            
            if len(result.coordinates) > 0:
                # 將 3D 座標投影到 2D
                coords_2d = self._project_to_2d(result.coordinates, resolution)
                
                # 繪製點
                for coord, score in zip(coords_2d, result.relevance_scores):
                    x, y = int(coord[0]), int(coord[1])
                    if 0 <= x < width and 0 <= y < height:
                        radius = int(5 * score)
                        color = [255, int(100 * score), 0]  # 橙色漸變
                        
                        # 繪製圓形
                        for dx in range(-radius, radius+1):
                            for dy in range(-radius, radius+1):
                                if dx*dx + dy*dy <= radius*radius:
                                    px, py = x + dx, y + dy
                                    if 0 <= px < width and 0 <= py < height:
                                        image[py, px] = color
        
        return image
    
    def _project_to_2d(
        self,
        coords_3d: np.ndarray,
        resolution: Tuple[int, int]
    ) -> np.ndarray:
        """將 3D 座標投影到 2D (簡化的正交投影)"""
        width, height = resolution
        
        # 正交投影 (俯視圖)
        coords_2d = coords_3d[:, :2]  # 取 X, Y
        
        # 正規化到圖像空間
        coords_2d = (coords_2d + 3) / 6  # 假設場景範圍 [-3, 3]
        coords_2d[:, 0] *= width
        coords_2d[:, 1] *= height
        
        return coords_2d
    
    def render_custom_view(
        self,
        camera_position: np.ndarray,
        look_at: np.ndarray,
        resolution: Tuple[int, int] = (1024, 768)
    ) -> np.ndarray:
        """
        從自訂視角渲染場景
        
        Args:
            camera_position: 相機位置 (x, y, z)
            look_at: 視線目標點 (x, y, z)
            resolution: 圖像解析度
        
        Returns:
            渲染的圖像
        """
        print(f"Rendering custom view from {camera_position} looking at {look_at}")
        
        # TODO: 實作自訂視角渲染
        # 這需要整合 NerfStudio 的相機系統
        
        # 模擬
        return self._simulate_render(resolution)
    
    def export_point_cloud(
        self,
        output_path: str,
        query: Optional[str] = None,
        threshold: float = 0.5
    ) -> str:
        """
        匯出點雲 (可選擇性地篩選特定語意)
        
        Args:
            output_path: 輸出 .ply 檔案路徑
            query: 語意查詢 (None = 匯出全部)
            threshold: 相關性閾值
        
        Returns:
            輸出檔案路徑
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if query:
            result = self.query_3d_semantic(query, threshold=threshold)
            coords = result.coordinates
            colors = np.tile([255, 0, 0], (len(coords), 1))  # 紅色
        else:
            # 匯出整個場景
            coords = np.random.randn(10000, 3)  # 模擬
            colors = np.random.randint(0, 255, (10000, 3))
        
        # 使用 Open3D 儲存
        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(coords)
        pcd.colors = o3d.utility.Vector3dVector(colors / 255.0)
        
        o3d.io.write_point_cloud(str(output_path), pcd)
        
        print(f"✓ Exported point cloud: {output_path}")
        
        return str(output_path)


class NerfStudioLERF:
    """
    NerfStudio LERF 模型包裝器
    
    實際整合 NerfStudio 的 LERF 實作
    """
    
    def __init__(self, config_path: str):
        """
        Args:
            config_path: NerfStudio 配置檔路徑
        """
        self.config_path = Path(config_path)
        
        # TODO: 載入 NerfStudio 模型
        # from nerfstudio.configs.method_configs import method_configs
        # from nerfstudio.pipelines.base_pipeline import Pipeline
        
        print(f"✓ NerfStudio LERF wrapper initialized")
    
    def query(self, text_features: torch.Tensor) -> torch.Tensor:
        """
        查詢 LERF 語意場
        
        Args:
            text_features: CLIP 文字特徵
        
        Returns:
            3D 相關性圖
        """
        # TODO: 實作 LERF 查詢
        pass


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test Semantic 3D Query")
    parser.add_argument("--model", type=str, required=True,
                       help="LERF 模型路徑")
    parser.add_argument("--query", type=str, default="chair",
                       help="語意查詢")
    parser.add_argument("--output", type=str, default="./output",
                       help="輸出目錄")
    
    args = parser.parse_args()
    
    # 初始化系統
    semantic = SemanticQuery(args.model)
    
    # 執行查詢
    print(f"\n{'='*60}")
    print(f"Semantic Query: '{args.query}'")
    print(f"{'='*60}")
    
    result = semantic.query_3d_semantic(args.query, threshold=0.5)
    
    print(f"\nResults:")
    print(f"  Points found: {len(result.coordinates)}")
    print(f"  Average score: {result.relevance_scores.mean():.3f}")
    
    if result.bounding_box:
        print(f"  Bounding box:")
        print(f"    Min: {result.bounding_box['min']}")
        print(f"    Max: {result.bounding_box['max']}")
        print(f"    Center: {result.bounding_box['center']}")
    
    # 生成俯視圖
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    topdown = semantic.render_topdown_view(
        height=5.0,
        resolution=(1024, 1024),
        highlight_query=args.query
    )
    
    # 儲存圖像
    topdown_path = output_dir / f"topdown_{args.query}.jpg"
    Image.fromarray(topdown).save(topdown_path)
    print(f"\n✓ Saved top-down view: {topdown_path}")
    
    # 匯出點雲
    pcd_path = output_dir / f"pointcloud_{args.query}.ply"
    semantic.export_point_cloud(str(pcd_path), query=args.query)
