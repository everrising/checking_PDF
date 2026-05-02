from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
import json
import os

class BaseLLMProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, system_prompt: str = None, **kwargs) -> str:
        pass
    
    @abstractmethod
    def analyze_paper_format(self, format_requirements: str, pdf_analysis: Dict[str, Any]) -> Dict[str, Any]:
        pass


class OpenAIProvider(BaseLLMProvider):
    def __init__(self, api_key: str, model: str = "gpt-4"):
        from openai import OpenAI
        self.client = OpenAI(api_key=api_key)
        self.model = model
    
    def generate(self, prompt: str, system_prompt: str = None, **kwargs) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = self.client.chat.completions.create(
            model=kwargs.get("model", self.model),
            messages=messages,
            temperature=kwargs.get("temperature", 0.3),
            max_tokens=kwargs.get("max_tokens", 4096)
        )
        
        return response.choices[0].message.content
    
    def analyze_paper_format(self, format_requirements: str, pdf_analysis: Dict[str, Any]) -> Dict[str, Any]:
        content_length = len(format_requirements)
        
        if content_length < 200:
            return {
                "overall_assessment": "无法获取足够的格式要求内容进行审查，建议手动检查期刊官网的格式要求",
                "issues": [],
                "missing_elements": [],
                "recommendations": [
                    "由于无法获取足够的格式要求内容，建议直接访问期刊官网查看最新的投稿指南",
                    "如果是自定义URL，请检查URL是否正确指向格式要求页面"
                ],
                "scrape_status": {
                    "success": False,
                    "message": "爬取失败：获取的格式要求内容过少，无法进行有效分析",
                    "content_length": content_length
                }
            }
        
        system_prompt = """你是一位专业的学术论文格式审查专家。你的任务是根据给定的会议/期刊格式要求，仔细审查论文PDF的格式，并列出所有不符合要求的地方。

【重要规则】：
1. 必须引用官方格式要求中的具体条款作为证据
2. 对于每一个发现的问题，requirement_reference字段必须包含从【以下是具体格式要求内容】中复制的原文
3. 如果格式要求内容不足或无法获取，必须在overall_assessment中说明"无法获取足够的格式要求内容进行审查"
4. 只关注格式问题，不关注论文的学术内容
5. 严格对照提供的格式要求，不要添加自己的假设

请按照以下结构输出你的分析结果（请以JSON格式输出）：
{
    "overall_assessment": "对论文格式的整体评估。如果无法获取格式要求，必须在这里说明：'无法获取足够的格式要求内容进行审查，建议手动检查期刊官网的格式要求'",
    "issues": [
        {
            "category": "问题类别（如：字体、页边距、标题格式、参考文献、图像位置等）",
            "severity": "严重程度（critical/high/medium/low）",
            "location": "问题位置（如：第3页，标题处）",
            "description": "详细描述问题",
            "requirement_reference": "【必须】从格式要求中引用的具体原文，使用\"\"\"包裹原文内容",
            "suggestion": "修改建议"
        }
    ],
    "missing_elements": [
        {
            "element": "缺失的元素名称",
            "description": "描述"
        }
    ],
    "recommendations": [
        "总体修改建议"
    ],
    "scrape_status": {
        "success": true,
        "message": "成功获取格式要求，基于以下内容进行分析",
        "source_url": "从格式要求中提取的URL（如果有）"
    }
}

【强制要求】：
- requirement_reference字段必须包含从格式要求中直接复制的原文
- 如果没有找到问题，issues数组可以为空数组
- 必须确保所有引用的内容都来自提供的格式要求
- 不要臆测格式要求，只基于提供的内容进行分析"""
        
        prompt = self._build_analysis_prompt(format_requirements, pdf_analysis)
        
        response = self.generate(prompt, system_prompt)
        return self._parse_json_response(response)
    
    def _build_analysis_prompt(self, format_requirements: str, pdf_analysis: Dict[str, Any]) -> str:
        prompt = "以下是期刊/会议的格式要求：\n"
        prompt += "=" * 80 + "\n"
        prompt += format_requirements[:10000]  # 限制长度
        prompt += "\n" + "=" * 80 + "\n\n"
        
        prompt += "以下是待检查论文的PDF分析结果：\n"
        prompt += "=" * 80 + "\n"
        
        doc_info = pdf_analysis.get('document_info', {})
        prompt += f"文档信息：\n"
        prompt += f"  - 标题: {doc_info.get('title', 'N/A')}\n"
        prompt += f"  - 作者: {doc_info.get('author', 'N/A')}\n"
        prompt += f"  - 页数: {pdf_analysis.get('page_count', 'N/A')}\n\n"
        
        layout_info = pdf_analysis.get('layout_info', [])
        prompt += f"页面布局信息（共{len(layout_info)}页）：\n"
        for i, page in enumerate(layout_info[:5]):  # 只展示前5页的摘要
            prompt += f"\n第{page['page_number']}页:\n"
            prompt += f"  - 尺寸: {page['width']} x {page['height']} 点\n"
            prompt += f"  - 行数: {len(page.get('lines', []))}\n"
            
            lines = page.get('lines', [])
            if lines:
                prompt += f"  - 前5行字体信息：\n"
                for j, line in enumerate(lines[:5]):
                    prompt += f"      {j+1}. 字体: {line.get('font_name', 'N/A')}, 大小: {line.get('font_size', 0)}, 文本: {line.get('text', '')[:50]}...\n"
        
        font_info = pdf_analysis.get('font_info', [])
        prompt += f"\n字体使用统计：\n"
        fonts_summary = {}
        for font in font_info:
            key = (font['font_name'], font['font_size'])
            if key not in fonts_summary:
                fonts_summary[key] = {'count': 0, 'pages': set()}
            fonts_summary[key]['count'] += font.get('count', 0)
            fonts_summary[key]['pages'].add(font['page_number'])
        
        for (name, size), info in fonts_summary.items():
            prompt += f"  - 字体: {name}, 大小: {size}pt, 出现次数: {info['count']}, 页码: {sorted(info['pages'])}\n"
        
        images_info = pdf_analysis.get('images_info', [])
        prompt += f"\n图像信息：\n"
        prompt += f"  - 总图像数: {len(images_info)}\n"
        for i, img in enumerate(images_info[:5]):
            prompt += f"    {i+1}. 第{img['page_number']}页, 尺寸: {img['width']}x{img['height']}\n"
        
        tables_info = pdf_analysis.get('tables_info', [])
        prompt += f"\n表格信息：\n"
        prompt += f"  - 总表格数: {len(tables_info)}\n"
        for i, table in enumerate(tables_info[:5]):
            prompt += f"    {i+1}. 第{table['page_number']}页, {table['row_count']}行 x {table['col_count']}列\n"
        
        text = pdf_analysis.get('text', '')
        prompt += f"\n论文文本内容（前10000字符）：\n"
        prompt += "-" * 80 + "\n"
        prompt += text[:10000]
        prompt += "\n" + "-" * 80 + "\n"
        
        prompt += "\n请根据以上格式要求和PDF分析结果，详细列出所有不符合格式要求的地方。请以JSON格式输出你的分析结果。"
        
        return prompt
    
    def _parse_json_response(self, response: str) -> Dict[str, Any]:
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                return json.loads(json_str)
        except (json.JSONDecodeError, ValueError):
            pass
        
        return {
            "overall_assessment": "解析失败，请查看原始响应",
            "raw_response": response,
            "issues": [],
            "missing_elements": [],
            "recommendations": []
        }


class DashScopeProvider(BaseLLMProvider):
    def __init__(self, api_key: str, model: str = "qwen-plus"):
        import dashscope
        dashscope.api_key = api_key
        self.model = model
        self.dashscope = dashscope
    
    def generate(self, prompt: str, system_prompt: str = None, **kwargs) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = self.dashscope.Generation.call(
            model=kwargs.get("model", self.model),
            messages=messages,
            temperature=kwargs.get("temperature", 0.3),
            max_tokens=kwargs.get("max_tokens", 4096)
        )
        
        if response.status_code == 200:
            return response.output.text
        else:
            raise Exception(f"DashScope API error: {response.code} - {response.message}")
    
    def analyze_paper_format(self, format_requirements: str, pdf_analysis: Dict[str, Any]) -> Dict[str, Any]:
        content_length = len(format_requirements)
        
        if content_length < 200:
            return {
                "overall_assessment": "无法获取足够的格式要求内容进行审查，建议手动检查期刊官网的格式要求",
                "issues": [],
                "missing_elements": [],
                "recommendations": [
                    "由于无法获取足够的格式要求内容，建议直接访问期刊官网查看最新的投稿指南",
                    "如果是自定义URL，请检查URL是否正确指向格式要求页面"
                ],
                "scrape_status": {
                    "success": False,
                    "message": "爬取失败：获取的格式要求内容过少，无法进行有效分析",
                    "content_length": content_length
                }
            }
        
        system_prompt = """你是一位专业的学术论文格式审查专家。你的任务是根据给定的会议/期刊格式要求，仔细审查论文PDF的格式，并列出所有不符合要求的地方。

【重要规则】：
1. 必须引用官方格式要求中的具体条款作为证据
2. 对于每一个发现的问题，requirement_reference字段必须包含从【以下是具体格式要求内容】中复制的原文
3. 如果格式要求内容不足或无法获取，必须在overall_assessment中说明"无法获取足够的格式要求内容进行审查"
4. 只关注格式问题，不关注论文的学术内容
5. 严格对照提供的格式要求，不要添加自己的假设

请按照以下结构输出你的分析结果（请以JSON格式输出）：
{
    "overall_assessment": "对论文格式的整体评估。如果无法获取格式要求，必须在这里说明：'无法获取足够的格式要求内容进行审查，建议手动检查期刊官网的格式要求'",
    "issues": [
        {
            "category": "问题类别（如：字体、页边距、标题格式、参考文献、图像位置等）",
            "severity": "严重程度（critical/high/medium/low）",
            "location": "问题位置（如：第3页，标题处）",
            "description": "详细描述问题",
            "requirement_reference": "【必须】从格式要求中引用的具体原文，使用\"\"\"包裹原文内容",
            "suggestion": "修改建议"
        }
    ],
    "missing_elements": [
        {
            "element": "缺失的元素名称",
            "description": "描述"
        }
    ],
    "recommendations": [
        "总体修改建议"
    ],
    "scrape_status": {
        "success": true,
        "message": "成功获取格式要求，基于以下内容进行分析",
        "source_url": "从格式要求中提取的URL（如果有）"
    }
}

【强制要求】：
- requirement_reference字段必须包含从格式要求中直接复制的原文
- 如果没有找到问题，issues数组可以为空数组
- 必须确保所有引用的内容都来自提供的格式要求
- 不要臆测格式要求，只基于提供的内容进行分析"""
        
        prompt = self._build_analysis_prompt(format_requirements, pdf_analysis)
        
        response = self.generate(prompt, system_prompt)
        return self._parse_json_response(response)
    
    def _build_analysis_prompt(self, format_requirements: str, pdf_analysis: Dict[str, Any]) -> str:
        prompt = "以下是期刊/会议的格式要求：\n"
        prompt += "=" * 80 + "\n"
        prompt += format_requirements[:10000]
        prompt += "\n" + "=" * 80 + "\n\n"
        
        prompt += "以下是待检查论文的PDF分析结果：\n"
        prompt += "=" * 80 + "\n"
        
        doc_info = pdf_analysis.get('document_info', {})
        prompt += f"文档信息：\n"
        prompt += f"  - 标题: {doc_info.get('title', 'N/A')}\n"
        prompt += f"  - 作者: {doc_info.get('author', 'N/A')}\n"
        prompt += f"  - 页数: {pdf_analysis.get('page_count', 'N/A')}\n\n"
        
        layout_info = pdf_analysis.get('layout_info', [])
        prompt += f"页面布局信息（共{len(layout_info)}页）：\n"
        for i, page in enumerate(layout_info[:5]):
            prompt += f"\n第{page['page_number']}页:\n"
            prompt += f"  - 尺寸: {page['width']} x {page['height']} 点\n"
            prompt += f"  - 行数: {len(page.get('lines', []))}\n"
            
            lines = page.get('lines', [])
            if lines:
                prompt += f"  - 前5行字体信息：\n"
                for j, line in enumerate(lines[:5]):
                    prompt += f"      {j+1}. 字体: {line.get('font_name', 'N/A')}, 大小: {line.get('font_size', 0)}, 文本: {line.get('text', '')[:50]}...\n"
        
        font_info = pdf_analysis.get('font_info', [])
        prompt += f"\n字体使用统计：\n"
        fonts_summary = {}
        for font in font_info:
            key = (font['font_name'], font['font_size'])
            if key not in fonts_summary:
                fonts_summary[key] = {'count': 0, 'pages': set()}
            fonts_summary[key]['count'] += font.get('count', 0)
            fonts_summary[key]['pages'].add(font['page_number'])
        
        for (name, size), info in fonts_summary.items():
            prompt += f"  - 字体: {name}, 大小: {size}pt, 出现次数: {info['count']}, 页码: {sorted(info['pages'])[:10]}\n"
        
        images_info = pdf_analysis.get('images_info', [])
        prompt += f"\n图像信息：\n"
        prompt += f"  - 总图像数: {len(images_info)}\n"
        for i, img in enumerate(images_info[:5]):
            prompt += f"    {i+1}. 第{img['page_number']}页, 尺寸: {img['width']}x{img['height']}\n"
        
        tables_info = pdf_analysis.get('tables_info', [])
        prompt += f"\n表格信息：\n"
        prompt += f"  - 总表格数: {len(tables_info)}\n"
        for i, table in enumerate(tables_info[:5]):
            prompt += f"    {i+1}. 第{table['page_number']}页, {table['row_count']}行 x {table['col_count']}列\n"
        
        text = pdf_analysis.get('text', '')
        prompt += f"\n论文文本内容（前10000字符）：\n"
        prompt += "-" * 80 + "\n"
        prompt += text[:10000]
        prompt += "\n" + "-" * 80 + "\n"
        
        prompt += "\n请根据以上格式要求和PDF分析结果，详细列出所有不符合格式要求的地方。请以JSON格式输出你的分析结果。"
        
        return prompt
    
    def _parse_json_response(self, response: str) -> Dict[str, Any]:
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                return json.loads(json_str)
        except (json.JSONDecodeError, ValueError):
            pass
        
        return {
            "overall_assessment": "解析失败，请查看原始响应",
            "raw_response": response,
            "issues": [],
            "missing_elements": [],
            "recommendations": []
        }


class LLMFactory:
    _providers = {
        'openai': OpenAIProvider,
        'dashscope': DashScopeProvider
    }
    
    @classmethod
    def create(cls, provider: str, **kwargs) -> BaseLLMProvider:
        if provider not in cls._providers:
            raise ValueError(f"Unknown LLM provider: {provider}. Available: {list(cls._providers.keys())}")
        
        return cls._providers[provider](**kwargs)
    
    @classmethod
    def list_providers(cls) -> List[str]:
        return list(cls._providers.keys())
