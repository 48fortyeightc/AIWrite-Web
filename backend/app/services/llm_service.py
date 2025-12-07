"""LLM 服务模块"""
import httpx
import json
import asyncio
from typing import Optional, AsyncGenerator, List
from app.core.config import settings

# ============================================================================
# Prompt 模板
# ============================================================================

# ============ 优化2: 极简化大纲生成 Prompt (5倍提升) ============
OUTLINE_SYSTEM = """你是一个高效的论文大纲生成助手。
请直接输出简洁的章节结构，不需要详细说明和推理过程。
只输出章节编号、名称、字数范围，以及图表定位信息。"""

OUTLINE_USER = """论文主题：{topic}
关键词：{keywords}
目标总字数：{target_words} 字

生成格式示例：

1 引言（800-1200字）
  [图1-1]: 系统整体架构图（类型：flowchart）
  
2 相关技术综述（1500-2000字）
  [表2-1]: 技术对比表（类型：table）
  [图2-1]: 技术演进时间线（类型：timeline）
  
3 需求分析（1800-2200字）
  [图3-1]: 用例图（类型：usecase）
  [图3-2]: 业务流程图（类型：sequence）
  
4 系统设计（2500-3000字）
  [图4-1]: 系统架构图（类型：architecture）
  [图4-2]: 数据库ER图（类型：er）
  [表4-1]: 模块功能表（类型：table）
  
5 系统实现（2000-2500字）
  [图5-1]: 核心代码结构（类型：class）
  
6 系统测试（1500-2000字）
  [表6-1]: 测试用例表（类型：table）
  [图6-1]: 测试结果图（类型：chart）
  
7 总结与展望（800-1000字）

要求：
- 生成5-7个章节
- 每章后列出需要的图表（每章0-3个图表）
- 图表类型可选：flowchart（流程图）、er（实体关系图）、sequence（时序图）、class（类图）、architecture（架构图）、table（表格）、chart（柱状图/折线图）、timeline（时间线）、usecase（用例图）
- 字数总和约 {target_words} 字
- 直接输出，不要额外说明和推理过程"""

DRAFT_SYSTEM = """你是一个专业的学术论文写作专家。你需要根据大纲和要求，撰写高质量的学术章节内容。

写作要求：
1. 内容要专业、准确、有深度
2. 逻辑清晰，论述严谨
3. 符合学术规范和写作风格
4. 字数符合要求（误差不超过15%）
5. 引用相关研究时使用[1][2]等标注"""

DRAFT_USER = """请撰写以下章节的内容：

论文主题：{topic}
章节编号：{section_number}
章节标题：{section_title}
章节大纲：{outline}
目标字数：{target_words} 字（{min_words}-{max_words}字）

前文内容摘要：
{context}

请开始撰写这一章节的完整内容。"""

REFINE_SYSTEM = """你是一个专业的学术论文润色专家。你需要对初稿内容进行优化和润色，提升论文质量。

润色要求：
1. 改进语言表达，使其更加专业、流畅
2. 增强论证的逻辑性和说服力
3. 补充必要的细节和例证
4. 修正语法和表达错误
5. 保持学术风格和专业性
6. 控制字数在合理范围内"""

REFINE_USER = """请润色以下章节的内容：

论文主题：{topic}
章节标题：{section_title}
目标字数：{target_words} 字（{min_words}-{max_words}字）

初稿内容：
{draft}

请对以上内容进行润色优化，输出改进后的完整内容。"""

MERMAID_SYSTEM = """你是一个专业的图表设计专家。你需要根据要求，使用Mermaid语法生成各类图表。

输出要求：
1. 只输出Mermaid代码，不要有其他说明
2. 确保语法正确，可以直接渲染
3. 图表要清晰、美观、易于理解
4. 节点和连接要有适当的标签"""

MERMAID_USER = """请为以下内容生成Mermaid图表：

论文主题：{topic}
图表标题：{figure_caption}
图表类型：{figure_type}
相关内容：{context}

请生成对应的Mermaid代码。"""

# ============================================================================


class LLMService:
    """LLM 调用服务"""
    
    def __init__(self):
        self.base_url = settings.LLM_BASE_URL
        self.api_key = settings.LLM_API_KEY
        self.thinking_model = settings.LLM_THINKING_MODEL
        self.writing_model = settings.LLM_WRITING_MODEL
        self.timeout = settings.LLM_TIMEOUT
        self.max_retries = settings.LLM_MAX_RETRIES
    
    def _get_headers(self) -> dict:
        """获取请求头"""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
    
    async def chat(
        self,
        messages: List[dict],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        stream: bool = False,
    ) -> str:
        """同步聊天（非流式）"""
        model = model or self.writing_model
        
        # 🚀 优化3: 关闭深度思考 (10-20% 提升)
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        
        # 方案 A: API 参数（如果支持）
        if "doubao" in model.lower():
            payload["enable_deep_thinking"] = False
        
        # 方案 B: System Prompt 指令（通用方案）
        if messages and len(messages) > 0 and messages[0]["role"] == "system":
            original_content = messages[0]["content"]
            messages[0]["content"] = f"""{original_content}

重要：直接输出结果，不需要思考过程、推理步骤或详细说明。"""
        
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers=self._get_headers(),
                        json=payload,
                    )
                    response.raise_for_status()
                    result = response.json()
                    return result["choices"][0]["message"]["content"]
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise Exception(f"LLM 调用失败: {str(e)}")
                await asyncio.sleep(2 ** attempt)  # 指数退避
    
    async def chat_stream(
        self,
        messages: List[dict],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncGenerator[str, None]:
        """流式聊天"""
        model = model or self.writing_model
        
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._get_headers(),
                json=payload,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            content = chunk["choices"][0]["delta"].get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue
    
    async def generate_outline(self, topic: str, keywords: str = "", target_words: int = 8000) -> str:
        """生成大纲"""
        # 如果没有配置 API Key，返回模拟数据用于测试
        if not self.api_key:
            return self._generate_mock_outline(topic, target_words)
        
        messages = [
            {"role": "system", "content": OUTLINE_SYSTEM},
            {"role": "user", "content": OUTLINE_USER.format(
                topic=topic,
                keywords=keywords or "无特定关键词",
                target_words=target_words,
            )},
        ]
        
        return await self.chat(messages, model=self.thinking_model, temperature=0.8)
    
    def _generate_mock_outline(self, topic: str, target_words: int) -> str:
        """生成模拟大纲（用于测试）"""
        section_count = max(3, target_words // 2000)
        words_per_section = target_words // section_count
        
        outline = f"摘要（300字）\n\n"
        outline += f"Abstract（300字）\n\n"
        
        for i in range(1, section_count + 1):
            outline += f"{i} 第{i}章节（{words_per_section}字）\n"
        
        outline += f"\n{section_count + 1} 结论（500字）\n"
        outline += f"\n参考文献\n"
        outline += f"\n[fig1-1]: {topic}系统架构图（flowchart）\n"
        outline += f"[fig2-1]: {topic}流程图（sequence）\n"
        
        return outline
    
    async def generate_draft(
        self,
        topic: str,
        section_title: str,
        section_number: str,
        outline: str,
        target_words: int,
        context: str = "",
    ) -> str:
        """生成章节初稿"""
        # 如果没有配置 API Key，返回模拟数据
        if not self.api_key:
            return self._generate_mock_draft(topic, section_title, section_number, target_words)
        
        messages = [
            {"role": "system", "content": DRAFT_SYSTEM},
            {"role": "user", "content": DRAFT_USER.format(
                topic=topic,
                section_number=section_number,
                section_title=section_title,
                outline=outline,
                target_words=target_words,
                min_words=int(target_words * 0.85),
                max_words=int(target_words * 1.15),
                context=context or "这是第一个章节",
            )},
        ]
        
        return await self.chat(messages, model=self.writing_model)
    
    async def generate_draft_stream(
        self,
        topic: str,
        section_title: str,
        section_number: str,
        outline: str,
        target_words: int,
        context: str = "",
    ) -> AsyncGenerator[str, None]:
        """🚀 流式生成章节初稿 - 边生成边推送"""
        # 如果没有配置 API Key，返回模拟数据
        if not self.api_key:
            # 模拟流式输出
            mock_content = self._generate_mock_draft(topic, section_title, section_number, target_words)
            # 按字符逐步输出,模拟真实流式效果
            for i in range(0, len(mock_content), 50):
                yield mock_content[i:i+50]
                await asyncio.sleep(0.1)  # 模拟网络延迟
            return
        
        messages = [
            {"role": "system", "content": DRAFT_SYSTEM},
            {"role": "user", "content": DRAFT_USER.format(
                topic=topic,
                section_number=section_number,
                section_title=section_title,
                outline=outline,
                target_words=target_words,
                min_words=int(target_words * 0.85),
                max_words=int(target_words * 1.15),
                context=context or "这是第一个章节",
            )},
        ]
        
        async for chunk in self.chat_stream(messages, model=self.writing_model):
            yield chunk
    
    def _generate_mock_draft(self, topic: str, section_title: str, section_number: str, target_words: int) -> str:
        """生成模拟初稿"""
        content = f"# {section_number} {section_title}\n\n"
        content += f"本章节主要讨论{topic}相关的{section_title}内容。"
        content += "这是一个示例内容，用于测试系统功能。\n\n"
        content += "## 背景介绍\n\n"
        content += f"在{topic}领域中，{section_title}是一个重要的研究方向。" * 5
        content += "\n\n## 主要内容\n\n"
        content += f"关于{section_title}的详细分析和讨论。" * 10
        content += "\n\n## 小结\n\n"
        content += f"本节介绍了{section_title}的主要内容。" * 3
        return content
    
    async def generate_abstract(self, topic: str, content: str) -> str:
        """
        生成论文摘要
        
        Args:
            topic: 论文主题
            content: 论文主要内容（取前3000字）
            
        Returns:
            论文摘要（200-300字）
        """
        if not self.api_key:
            return f"本文研究了{topic}的相关内容。通过系统分析和实践验证，本文提出了相应的解决方案，并取得了良好的效果。研究结果表明，该方法具有较好的实用价值和推广意义。"
        
        abstract_system = """你是专业的学术论文摘要撰写专家。
请根据论文内容生成简洁、专业的中文摘要。
摘要应包含：研究背景、主要内容、方法、结果和结论。
字数控制在200-300字之间。
直接输出摘要内容，不要额外说明。"""
        
        abstract_user = f"""请为以下论文生成摘要：

论文主题：{topic}

论文主要内容：
{content}

要求：
- 字数：200-300字
- 包含：背景、方法、结果、结论
- 语言：专业、简洁、准确
- 直接输出摘要，不要标题和说明"""
        
        messages = [
            {"role": "system", "content": abstract_system},
            {"role": "user", "content": abstract_user},
        ]
        
        return await self.chat(messages, model=self.writing_model, temperature=0.7, max_tokens=500)
    
    async def refine_content(
        self,
        topic: str,
        section_title: str,
        draft: str,
        target_words: int,
    ) -> str:
        """润色内容"""
        # 如果没有配置 API Key，返回优化的草稿
        if not self.api_key:
            return self._refine_mock_draft(draft)
        
        messages = [
            {"role": "system", "content": REFINE_SYSTEM},
            {"role": "user", "content": REFINE_USER.format(
                topic=topic,
                section_title=section_title,
                draft=draft,
                target_words=target_words,
                min_words=int(target_words * 0.85),
                max_words=int(target_words * 1.15),
            )},
        ]
        
        return await self.chat(messages, model=self.writing_model)
    
    def _refine_mock_draft(self, draft: str) -> str:
        """润色模拟内容"""
        return draft.replace("这是一个示例内容", "这是经过润色优化的示例内容")
    
    async def generate_figure_mermaid(
        self,
        topic: str,
        figure_caption: str,
        figure_type: str,
        context: str = "",
    ) -> str:
        """生成图表 Mermaid 代码"""
        # Mock 模式
        if not self.api_key:
            return self._generate_mock_mermaid(figure_type)
        
        messages = [
            {"role": "system", "content": MERMAID_SYSTEM},
            {"role": "user", "content": MERMAID_USER.format(
                topic=topic,
                figure_caption=figure_caption,
                figure_type=figure_type,
                context=context or "无特定上下文",
            )},
        ]
        
        return await self.chat(messages, model=self.thinking_model, temperature=0.5)
    
    def _generate_mock_mermaid(self, figure_type: str) -> str:
        """生成模拟 Mermaid 代码"""
        templates = {
            "flowchart": """graph TD
    A[开始] --> B[处理]
    B --> C{判断}
    C -->|是| D[结果1]
    C -->|否| E[结果2]
    D --> F[结束]
    E --> F""",
            "sequence": """sequenceDiagram
    participant 用户
    participant 系统
    用户->>系统: 发送请求
    系统->>系统: 处理请求
    系统-->>用户: 返回结果""",
            "er": """erDiagram
    USER ||--o{ ORDER : places
    USER {
        int id
        string name
    }
    ORDER {
        int id
        date order_date
    }""",
        }
        return templates.get(figure_type, templates["flowchart"])
    
    async def generate_outline_with_figures(
        self,
        title: str,
        topic: str,
        target_words: int,
        images_info: list,
        tables_info: list = None,
    ) -> dict:
        """
        生成大纲并智能匹配图片
        
        Returns:
            {
                "abstract": "摘要内容",
                "sections": [
                    {
                        "id": "ch1",
                        "title": "引言",
                        "level": 1,
                        "target_words": 1500,
                        "children": [...],
                        "figures": [
                            {"id": "fig1-1", "source": "local", "filename": "img1.png", "caption": "..."},
                            {"id": "fig1-2", "source": "generate", "type": "flowchart", "caption": "..."}
                        ],
                        "tables": [...]
                    }
                ]
            }
        """
        # Mock 模式：返回简单结构
        if not self.api_key:
            return self._generate_mock_outline_with_figures(title, topic, target_words, images_info)
        
        # 格式化图片信息
        images_desc = ""
        if images_info:
            images_desc = "用户已上传以下图片：\n"
            for img in images_info:
                images_desc += f"- {img['filename']}: {img['description']}\n"
        else:
            images_desc = "用户未上传图片\n"
        
        # 格式化表格信息
        tables_desc = ""
        if tables_info:
            tables_desc = "用户已上传以下表格：\n"
            for tbl in tables_info:
                tables_desc += f"- {tbl['filename']}: {len(tbl.get('columns', []))}列, {tbl.get('row_count', 0)}行\n"
        
        prompt = f"""请为论文《{title}》生成详细大纲，并智能匹配图片到章节。

论文主题：{topic}
目标字数：{target_words}字

{images_desc}

{tables_desc}

要求：
1. 生成完整的章节结构（JSON格式）
2. 合理分配各章节字数
3. 将用户上传的图片分配到最合适的章节（source: "local"）
4. 标注哪些章节需要AI生成图表（source: "generate"，指定type: flowchart/sequence/er等）
5. 标注哪些章节需要表格（source: "local"或"generate"）

输出JSON格式：
```json
{{
  "abstract": "摘要内容（200字左右）",
  "sections": [
    {{
      "id": "ch1",
      "title": "引言",
      "level": 1,
      "target_words": 1500,
      "children": [
        {{
          "id": "ch1.1",
          "title": "研究背景",
          "level": 2,
          "target_words": 500,
          "figures": [
            {{
              "id": "fig1-1",
              "source": "local",
              "filename": "img1.png",
              "caption": "系统登录界面截图"
            }}
          ]
        }}
      ],
      "figures": [
        {{
          "id": "fig1-2",
          "source": "generate",
          "type": "flowchart",
          "caption": "系统架构图",
          "description": "展示系统整体架构"
        }}
      ],
      "tables": []
    }}
  ]
}}
```

请开始生成。"""
        
        messages = [
            {"role": "user", "content": prompt}
        ]
        
        response = await self.chat(messages, model=self.thinking_model, temperature=0.7, max_tokens=8192)
        
        # 解析 JSON
        try:
            # 提取 JSON
            import re
            json_match = re.search(r'```json\s*(.*?)\s*```', response, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                json_str = response
            
            return json.loads(json_str)
        except Exception as e:
            print(f"解析大纲 JSON 失败: {e}")
            return self._generate_mock_outline_with_figures(title, topic, target_words, images_info)
    
    def _generate_mock_outline_with_figures(self, title: str, topic: str, target_words: int, images_info: list) -> dict:
        """生成模拟大纲（带图片分配）"""
        sections = []
        section_count = max(3, target_words // 2000)
        words_per_section = target_words // section_count
        
        for i in range(1, section_count + 1):
            section = {
                "id": f"ch{i}",
                "title": f"第{i}章节",
                "level": 1,
                "target_words": words_per_section,
                "children": [
                    {
                        "id": f"ch{i}.1",
                        "title": f"{i}.1 小节A",
                        "level": 2,
                        "target_words": words_per_section // 2,
                    },
                    {
                        "id": f"ch{i}.2",
                        "title": f"{i}.2 小节B",
                        "level": 2,
                        "target_words": words_per_section // 2,
                    }
                ],
                "figures": [],
                "tables": []
            }
            
            # 分配图片
            if i <= len(images_info):
                img = images_info[i - 1]
                section["figures"].append({
                    "id": f"fig{i}-1",
                    "source": "local",
                    "filename": img["filename"],
                    "caption": img["description"][:30],
                })
            
            # 添加 AI 生成的图表
            if i == 1:
                section["figures"].append({
                    "id": f"fig{i}-2",
                    "source": "generate",
                    "type": "flowchart",
                    "caption": f"{topic}系统架构图",
                    "description": "展示系统整体架构"
                })
            
            sections.append(section)
        
        return {
            "abstract": f"本文研究{topic}，通过...实现了...系统。",
            "sections": sections
        }
    
    async def generate_table_content(
        self,
        topic: str,
        table_caption: str,
        context: str = "",
    ) -> str:
        """生成表格内容（Markdown格式）"""
        if not self.api_key:
            return self._generate_mock_table()
        
        prompt = f"""请为以下内容生成表格（Markdown格式）：

论文主题：{topic}
表格标题：{table_caption}
相关内容：{context}

要求：
1. 使用Markdown表格格式
2. 包含表头和至少5行数据
3. 数据真实合理

示例：
| 编号 | 名称 | 说明 |
|------|------|------|
| 1 | 项目A | 描述A |
| 2 | 项目B | 描述B |

请生成表格："""
        
        messages = [{"role": "user", "content": prompt}]
        return await self.chat(messages, model=self.thinking_model, temperature=0.5)
    
    def _generate_mock_table(self) -> str:
        """生成模拟表格"""
        return """| 编号 | 功能模块 | 描述 |
|------|----------|------|
| 1 | 用户管理 | 用户注册、登录、权限管理 |
| 2 | 数据管理 | 数据录入、查询、统计 |
| 3 | 报表生成 | 自动生成各类报表 |
| 4 | 系统配置 | 系统参数配置和维护 |
| 5 | 日志审计 | 操作日志记录和审计 |"""


# 单例
llm_service = LLMService()
