"""Vision API 服务 - 图片识别"""
import base64
from pathlib import Path
from typing import List, Optional
import httpx
from app.core.config import settings


class VisionService:
    """Vision API 服务，用于图片识别"""
    
    def __init__(self):
        self.api_key = settings.LLM_API_KEY
        self.base_url = settings.LLM_BASE_URL
        self.vision_model = getattr(settings, 'LLM_VISION_MODEL', 'doubao-vision-pro-32k')
    
    def _encode_image(self, image_path: str | Path) -> tuple[str, str]:
        """将图片编码为 base64"""
        path = Path(image_path)
        
        # 根据扩展名确定 MIME 类型
        suffix = path.suffix.lower()
        mime_types = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".webp": "image/webp",
        }
        mime_type = mime_types.get(suffix, "image/png")
        
        with open(path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode("utf-8")
        
        return image_data, mime_type
    
    async def analyze_image(self, image_path: str | Path, prompt: Optional[str] = None) -> str:
        """
        分析单张图片
        
        Args:
            image_path: 图片路径
            prompt: 自定义提示词，默认为通用识别
            
        Returns:
            图片描述文本
        """
        if not self.api_key:
            # Mock 模式
            return f"图片：{Path(image_path).name}（Mock 模式，未实际识别）"
        
        image_data, mime_type = self._encode_image(image_path)
        
        if prompt is None:
            prompt = "请用一句话描述这张图片的内容，用于学术论文写作。不超过50个字。"
        
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.vision_model,
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt},
                                    {
                                        "type": "image_url",
                                        "image_url": {
                                            "url": f"data:{mime_type};base64,{image_data}"
                                        }
                                    }
                                ]
                            }
                        ],
                        "max_tokens": 200,
                    }
                )
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"].strip()
        
        except Exception as e:
            print(f"Vision API 调用失败: {e}")
            return f"图片：{Path(image_path).name}（识别失败）"
    
    async def analyze_images_batch(self, image_paths: List[str | Path]) -> List[str]:
        """
        批量分析多张图片（一次 API 调用）
        
        Args:
            image_paths: 图片路径列表
            
        Returns:
            图片描述列表
        """
        if not self.api_key:
            # Mock 模式
            return [f"图片：{Path(p).name}（Mock 模式）" for p in image_paths]
        
        if not image_paths:
            return []
        
        # 构建批量识别的提示词
        prompt = f"""请依次识别以下 {len(image_paths)} 张图片，每张图片用一句话描述其内容（用于学术论文写作）。

要求：
1. 每张图片的描述不超过 50 个字
2. 指出图片类型（如系统截图、流程图、界面截图等）
3. 按顺序输出，每行一个描述，不要编号

图片顺序：
""" + "\n".join(f"{i+1}. {Path(p).name}" for i, p in enumerate(image_paths))
        
        prompt += """

请严格按以下格式输出（每行一个描述，不要编号）：
系统登录界面截图，包含用户名密码输入框
用户管理模块界面，展示用户列表和操作按钮
..."""
        
        # 编码所有图片
        content = [{"type": "text", "text": prompt}]
        for img_path in image_paths:
            image_data, mime_type = self._encode_image(img_path)
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:{mime_type};base64,{image_data}"
                }
            })
        
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.vision_model,
                        "messages": [
                            {
                                "role": "user",
                                "content": content
                            }
                        ],
                        "max_tokens": 500,
                    }
                )
                response.raise_for_status()
                result = response.json()
                
                # 解析响应，按行分割
                content_text = result["choices"][0]["message"]["content"].strip()
                descriptions = [line.strip() for line in content_text.split('\n') if line.strip()]
                
                # 清理可能的编号
                descriptions = [desc.lstrip('0123456789.、- ') for desc in descriptions]
                
                # 确保返回数量一致
                while len(descriptions) < len(image_paths):
                    descriptions.append("图片内容")
                
                return descriptions[:len(image_paths)]
        
        except Exception as e:
            print(f"Vision API 批量调用失败: {e}")
            # 失败时回退到逐张识别
            results = []
            for img_path in image_paths:
                try:
                    desc = await self.analyze_image(img_path)
                    results.append(desc)
                except:
                    results.append(f"图片：{Path(img_path).name}（识别失败）")
            return results


# 全局单例
vision_service = VisionService()
