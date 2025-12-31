"""
Ollama VLM Interface
===================
本地 Vision Language Model 推理介面
使用 Ollama 提供的本地 API 進行圖像分析
"""

import base64
import json
import requests
from typing import Dict, List, Optional, Union
from pathlib import Path
from PIL import Image
import io
import numpy as np
from dataclasses import dataclass


@dataclass
class VLMResponse:
    """VLM 回應資料結構"""
    text: str
    coordinates: Optional[Dict[str, any]] = None
    confidence: Optional[float] = None
    reasoning: Optional[str] = None


class OllamaVLM:
    """
    Ollama VLM 介面
    
    支援的模型:
    - llava:7b - LLaVA 1.5 (7B)
    - llava:13b - LLaVA 1.5 (13B) 
    - llava:7b-q4_0 - 4-bit 量化版本 (節省記憶體)
    - bakllava - BakLLaVA (更好的 OCR)
    """
    
    def __init__(
        self,
            model: str = "llava:7b",
        base_url: str = "http://localhost:11434",
        timeout: int = 120
    ):
        """
        Args:
            model: Ollama 模型名稱
            base_url: Ollama API 端點
            timeout: 請求超時時間 (秒)
        """
        self.model = model
        self.base_url = base_url
        self.timeout = timeout
        self.api_url = f"{base_url}/api/generate"
        
        # 檢查連接
        self._check_connection()
        
        print(f"✓ Ollama VLM initialized")
        print(f"  Model: {self.model}")
        print(f"  API: {self.base_url}")
    
    def _check_connection(self) -> None:
        """檢查 Ollama 服務是否運行"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            response.raise_for_status()
            
            # 檢查模型是否存在
            models = response.json().get("models", [])
            model_names = [m["name"] for m in models]
            
            if self.model not in model_names:
                print(f"⚠ Warning: Model '{self.model}' not found")
                print(f"  Available models: {', '.join(model_names)}")
                print(f"  Pull model: ollama pull {self.model}")
                
        except requests.exceptions.RequestException as e:
            raise ConnectionError(
                f"Cannot connect to Ollama at {self.base_url}. "
                f"Is Ollama running? Start with: ollama serve"
            ) from e
    
    def _encode_image(self, image: Union[str, Path, Image.Image, np.ndarray]) -> str:
        """
        將圖像編碼為 base64
        
        Args:
            image: 圖像路徑、PIL Image 或 numpy array
        
        Returns:
            base64 編碼的圖像字串
        """
        if isinstance(image, (str, Path)):
            # 從檔案載入
            with open(image, "rb") as f:
                image_data = f.read()
        elif isinstance(image, Image.Image):
            # PIL Image
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG")
            image_data = buffer.getvalue()
        elif isinstance(image, np.ndarray):
            # Numpy array
            pil_image = Image.fromarray(image)
            buffer = io.BytesIO()
            pil_image.save(buffer, format="JPEG")
            image_data = buffer.getvalue()
        else:
            raise ValueError(f"Unsupported image type: {type(image)}")
        
        return base64.b64encode(image_data).decode('utf-8')
    
    def generate(
        self,
        prompt: str,
        image: Union[str, Path, Image.Image, np.ndarray],
        stream: bool = False,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        生成 VLM 回應
        
        Args:
            prompt: 文字提示
            image: 輸入圖像
            stream: 是否串流輸出
            temperature: 溫度參數 (0-1)
            max_tokens: 最大 token 數
        
        Returns:
            生成的文字
        """
        # 編碼圖像
        image_b64 = self._encode_image(image)
        
        # 建立請求
        payload = {
            "model": self.model,
            "prompt": prompt,
            "images": [image_b64],
            "stream": stream,
            "options": {
                "temperature": temperature,
            }
        }
        
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens
        
        # 發送請求
        response = requests.post(
            self.api_url,
            json=payload,
            timeout=self.timeout,
            stream=stream
        )
        response.raise_for_status()
        
        if stream:
            # 處理串流回應
            full_response = ""
            for line in response.iter_lines():
                if line:
                    json_response = json.loads(line)
                    if "response" in json_response:
                        full_response += json_response["response"]
                        print(json_response["response"], end="", flush=True)
            print()  # 換行
            return full_response
        else:
            # 處理完整回應
            return response.json()["response"]
    
    def analyze_space(
        self,
        image: Union[str, Path, Image.Image, np.ndarray],
        question: str,
        extract_coordinates: bool = True
    ) -> VLMResponse:
        """
        分析空間並回答問題
        
        Args:
            image: 場景圖像 (俯視圖或透視圖)
            question: 空間推理問題
            extract_coordinates: 是否提取座標資訊
        
        Returns:
            VLMResponse 物件
        """
        # 構建提示
        prompt = f"""You are an expert spatial reasoning AI analyzing a 3D indoor scene.

Question: {question}

Instructions:
1. Carefully analyze the room layout, furniture positions, and available spaces
2. Consider practical constraints (traffic flow, outlet locations, natural light)
3. Provide specific location recommendations with reasoning

"""
        
        if extract_coordinates:
            prompt += """4. Output your answer in JSON format:
{
  "recommendation": "Brief recommendation text",
  "coordinates": {
    "x": <x_position>,
    "y": <y_position>,
    "z": <z_position (if applicable)>
  },
  "reasoning": "Detailed reasoning for this location"
}
"""
        
        prompt += "\nPlease analyze and respond:"
        
        # 生成回應
        response_text = self.generate(
            prompt=prompt,
            image=image,
            temperature=0.3,  # 較低溫度以獲得更穩定的輸出
        )
        
        # 解析回應
        if extract_coordinates:
            try:
                # 嘗試提取 JSON
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                
                if json_start != -1 and json_end > json_start:
                    json_str = response_text[json_start:json_end]
                    parsed = json.loads(json_str)
                    
                    return VLMResponse(
                        text=response_text,
                        coordinates=parsed.get("coordinates"),
                        reasoning=parsed.get("reasoning"),
                        confidence=parsed.get("confidence")
                    )
            except json.JSONDecodeError:
                print("⚠ Warning: Could not parse JSON from response")
        
        return VLMResponse(text=response_text)
    
    def analyze_topdown(
        self,
        topdown_image: Union[str, Path, Image.Image, np.ndarray],
        query: str
    ) -> VLMResponse:
        """
        分析俯視圖並回答空間問題
        
        特別最佳化用於俯視圖的提示
        
        Args:
            topdown_image: 俯視圖圖像
            query: 查詢問題
        
        Returns:
            VLMResponse
        """
        prompt = f"""You are analyzing a top-down view of an indoor space.

The image shows:
- Room layout from above (bird's eye view)
- Furniture and object positions
- Empty spaces and pathways

Task: {query}

Analyze the layout and provide:
1. Optimal location (describe relative position)
2. Approximate coordinates if possible (as percentage of room dimensions)
3. Reasoning considering:
   - Available space
   - Traffic flow
   - Proximity to relevant features
   - Functional requirements

Respond in clear, structured format."""
        
        return self.analyze_space(
            image=topdown_image,
            question=prompt,
            extract_coordinates=True
        )
    
    def batch_analyze(
        self,
        images: List[Union[str, Path, Image.Image]],
        questions: List[str],
        batch_size: int = 1  # Ollama 本地推理建議單張處理
    ) -> List[VLMResponse]:
        """
        批次分析多張圖像
        
        Args:
            images: 圖像列表
            questions: 問題列表
            batch_size: 批次大小
        
        Returns:
            VLMResponse 列表
        """
        if len(images) != len(questions):
            raise ValueError("Number of images and questions must match")
        
        results = []
        
        from tqdm import tqdm
        for img, q in tqdm(zip(images, questions), total=len(images), desc="Analyzing"):
            response = self.analyze_space(img, q)
            results.append(response)
        
        return results


# LangChain 整合 (可選)
try:
    from langchain_community.llms import Ollama as LangChainOllama
    from langchain.callbacks.manager import CallbackManager
    from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler
    
    class LangChainVLM:
        """LangChain 整合的 VLM 介面"""
        
        def __init__(self, model: str = "llava:7b-q4_0"):
            self.llm = LangChainOllama(
                model=model,
                callback_manager=CallbackManager([StreamingStdOutCallbackHandler()])
            )
            print(f"✓ LangChain VLM initialized with {model}")
        
        def invoke(self, prompt: str) -> str:
            """調用 LLM"""
            return self.llm.invoke(prompt)

except ImportError:
    print("[WARNING] LangChain not installed, LangChainVLM not available")
    LangChainVLM = None


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test Ollama VLM")
    parser.add_argument("--image", type=str, required=True,
                       help="測試圖像路徑")
    parser.add_argument("--question", type=str, 
                       default="Describe this image in detail.",
                       help="提問")
    parser.add_argument("--model", type=str, default="llava:7b-q4_0",
                       help="Ollama 模型")
    
    args = parser.parse_args()
    
    # 初始化 VLM
    vlm = OllamaVLM(model=args.model)
    
    # 分析圖像
    print(f"\nAnalyzing image: {args.image}")
    print(f"Question: {args.question}\n")
    
    response = vlm.analyze_space(
        image=args.image,
        question=args.question
    )
    
    print(f"\n{'='*60}")
    print("Response:")
    print(f"{'='*60}")
    print(response.text)
    
    if response.coordinates:
        print(f"\nCoordinates: {response.coordinates}")
    
    if response.reasoning:
        print(f"\nReasoning: {response.reasoning}")
