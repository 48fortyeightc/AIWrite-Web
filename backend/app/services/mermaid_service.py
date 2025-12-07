"""Mermaid 服务 - 生成和渲染 Mermaid 图表"""
from pathlib import Path
from typing import Optional


class MermaidService:
    """Mermaid 图表服务"""
    
    async def render_to_png(self, mermaid_code: str, output_path: str | Path) -> Path:
        """
        将 Mermaid 代码渲染为 PNG 图片
        
        Args:
            mermaid_code: Mermaid 代码
            output_path: 输出路径
            
        Returns:
            生成的图片路径
            
        Note:
            目前暂未实现 Playwright 渲染，前端使用 mermaid.js 实时渲染
            需要导出时再实现此功能
        """
        # TODO: 使用 Playwright 渲染 Mermaid
        # 当前阶段，前端直接渲染 Mermaid 代码，不需要后端渲染
        raise NotImplementedError("PNG 渲染功能将在导出阶段实现")
    
    def validate_mermaid_code(self, mermaid_code: str, diagram_type: str) -> bool:
        """
        简单验证 Mermaid 代码格式
        
        Args:
            mermaid_code: Mermaid 代码
            diagram_type: 图表类型
            
        Returns:
            是否有效
        """
        if not mermaid_code or not mermaid_code.strip():
            return False
        
        # 基本格式检查
        type_keywords = {
            "flowchart": ["graph", "flowchart"],
            "sequence": ["sequenceDiagram"],
            "class": ["classDiagram"],
            "er": ["erDiagram"],
            "gantt": ["gantt"],
            "pie": ["pie"],
        }
        
        keywords = type_keywords.get(diagram_type, [])
        if not keywords:
            return True  # 未知类型，不验证
        
        # 检查是否包含类型关键字
        return any(keyword in mermaid_code for keyword in keywords)


# 全局单例
mermaid_service = MermaidService()
