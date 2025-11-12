"""Ollama 客户端 - 用于 AI 建议和报表生成"""

import requests
import json
from typing import Dict, List, Any, Optional
import os


class OllamaClient:
    """Ollama API 客户端"""

    def __init__(
        self, 
        base_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        """
        初始化 Ollama 客户端
        
        Args:
            base_url: Ollama 服务地址，默认 http://localhost:11434
            model: 使用的模型名称，默认 llama2
        """
        self.base_url = base_url or os.getenv(
            "FAVA_MIRATO_OLLAMA_URL",
            "http://localhost:11434"
        )
        self.model = model or os.getenv(
            "FAVA_MIRATO_OLLAMA_MODEL",
            "llama2"
        )

    def is_available(self) -> bool:
        """检查 Ollama 服务是否可用"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=2)
            return response.status_code == 200
        except:
            return False

    def generate(
        self, 
        prompt: str, 
        system: Optional[str] = None,
        context: Optional[List[int]] = None
    ) -> Dict[str, Any]:
        """
        生成文本
        
        Args:
            prompt: 用户提示
            system: 系统提示（可选）
            context: 上下文（可选）
            
        Returns:
            生成结果字典
        """
        if not self.is_available():
            return {
                "success": False,
                "error": "Ollama 服务不可用",
            }

        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
            }
            
            if system:
                payload["system"] = system
            
            if context:
                payload["context"] = context

            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            
            result = response.json()
            return {
                "success": True,
                "response": result.get("response", ""),
                "context": result.get("context"),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }

    def suggest_query_optimization(
        self, 
        bql_query: str,
        query_result: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        建议查询优化
        
        Args:
            bql_query: 当前 BQL 查询
            query_result: 查询结果（可选）
            
        Returns:
            优化建议
        """
        system_prompt = """你是一个 Beancount BQL 查询优化专家。
你的任务是分析用户提供的 BQL 查询，并提供优化建议。
请用中文回答。"""

        user_prompt = f"""请分析以下 BQL 查询并提供优化建议：

```sql
{bql_query}
```

"""
        if query_result:
            user_prompt += f"""查询返回了 {query_result.get('row_count', 0)} 行数据。
"""
        
        user_prompt += """请提供：
1. 查询的潜在问题
2. 性能优化建议
3. 可能的改进方案"""

        return self.generate(user_prompt, system=system_prompt)

    def generate_report_description(
        self,
        query_result: Dict[str, Any],
        chart_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        生成报表描述
        
        Args:
            query_result: 查询结果
            chart_type: 图表类型（可选）
            
        Returns:
            报表描述
        """
        system_prompt = """你是一个财务数据分析专家。
你的任务是分析财务数据并生成清晰、有用的报表描述。
请用中文回答。"""

        columns = query_result.get("columns", [])
        row_count = query_result.get("row_count", 0)
        rows = query_result.get("rows", [])[:10]  # 只取前10行作为示例

        user_prompt = f"""请分析以下财务数据并生成报表描述：

数据列：{', '.join(columns)}
数据行数：{row_count}
示例数据（前10行）：
{json.dumps(rows, indent=2, ensure_ascii=False)}

"""
        if chart_type:
            user_prompt += f"图表类型：{chart_type}\n"
        
        user_prompt += """请提供：
1. 数据摘要
2. 关键发现
3. 建议和洞察"""

        return self.generate(user_prompt, system=system_prompt)

    def suggest_chart_type(
        self,
        query_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        建议合适的图表类型
        
        Args:
            query_result: 查询结果
            
        Returns:
            图表类型建议
        """
        system_prompt = """你是一个数据可视化专家。
你的任务是根据数据特征建议最合适的图表类型。
请用中文回答。"""

        columns = query_result.get("columns", [])
        row_count = query_result.get("row_count", 0)

        user_prompt = f"""请根据以下数据特征建议最合适的图表类型：

数据列：{', '.join(columns)}
数据行数：{row_count}

请推荐：
1. 最合适的图表类型（如：折线图、柱状图、饼图等）
2. 推荐理由
3. 配置建议"""

        return self.generate(user_prompt, system=system_prompt)

