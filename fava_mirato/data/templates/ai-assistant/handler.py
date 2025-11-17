"""AI助手模板Handler - 提供AI查询路由"""

import os
import json as json_lib
import logging
from typing import Dict, Any
from flask import request, jsonify, g

from fava_mirato.core.api import TemplateHandler, TemplateContext

logger = logging.getLogger(__name__)


class AIAssistantHandler(TemplateHandler):
    """AI助手模板Handler"""

    def __init__(self):
        super().__init__()
        # 注册AI查询路由 - 注意：handler必须是可调用的函数
        self.register_route('query', self.handle_ai_query, methods=['POST'])

    def check_dependencies(self) -> Dict[str, Any]:
        """检查Ollama依赖"""
        try:
            import requests
            ollama_url = os.getenv('FAVA_MIRATO_OLLAMA_URL', 'http://localhost:11434')
            response = requests.get(f"{ollama_url}/api/tags", timeout=5)
            return {
                "available": response.status_code == 200,
                "error": None if response.status_code == 200 else "Ollama服务不可用"
            }
        except Exception as e:
            return {
                "available": False,
                "error": f"无法连接到Ollama: {str(e)}"
            }

    async def handle_request(
        self, user_input: Dict[str, Any], context: TemplateContext
    ) -> Dict[str, Any]:
        """处理用户请求（用于表单提交）"""
        # AI助手主要通过API路由处理，这里可以返回空结果
        return {
            "has_result": False,
            "message": "请使用API接口进行查询"
        }

    def handle_ai_query(self):
        """处理AI查询请求"""
        try:
            data = request.get_json()
            user_query = data.get('query', '')
            
            if not user_query:
                return jsonify({
                    'success': False,
                    'error': '缺少查询内容'
                }), 400
            
            # 从g对象获取extension
            try:
                extension = g.mirato_extension
            except AttributeError:
                return jsonify({
                    'success': False,
                    'error': '无法获取扩展实例（g.mirato_extension不存在）'
                }), 500
            
            if not extension:
                return jsonify({
                    'success': False,
                    'error': '扩展实例为空'
                }), 500
            
            if not hasattr(extension, 'template_context') or not extension.template_context:
                return jsonify({
                    'success': False,
                    'error': '模板上下文未初始化'
                }), 500
            
            context = extension.template_context
            
            # 获取账户信息用于提示AI
            accounts = context.get_accounts()
            account_names = [acc['name'] for acc in accounts[:20]]
            
            # 调用Ollama生成BQL查询
            import requests
            
            ollama_url = os.getenv('FAVA_MIRATO_OLLAMA_URL', 'http://localhost:11434')
            # 允许从请求中指定模型，否则使用环境变量或默认值
            ollama_model = data.get('model') or os.getenv('FAVA_MIRATO_OLLAMA_MODEL', 'gemma3:12b')
            
            # 构建提示词 - 简化提示词以加快响应
            sample_accounts = ', '.join(account_names[:5]) if account_names else 'Assets:Cash, Expenses:Food'
            
            # 获取当前日期用于计算最近三个月
            from datetime import datetime, timedelta
            today = datetime.now()
            three_months_ago = today - timedelta(days=90)
            three_months_ago_str = three_months_ago.strftime('%Y-%m-%d')
            
            system_prompt = f"""你是BQL查询专家。根据用户描述生成标准BQL查询。

重要要求：
1. 始终使用 FROM postings（postings 表包含 account、date、year、month、currency、number、position 等字段）
2. 日期过滤：
   - 使用 date_add(today(), -N) 函数来计算相对日期
   - 比较日期时使用 date 字段，但不要用字符串，使用 date_add 函数
   - 在 WHERE 或 HAVING 子句中比较：date >= date_add(today(), -90) 表示最近90天
   - 可以使用 year, month 字段进行分组：GROUP BY year, month
3. 只有在确实需要时才使用 GROUP BY，与 SELECT 中的聚合保持一致
4. 合理使用 WHERE 过滤：
   - 账户匹配：account ~ '^Expenses' 表示所有支出账户
   - 日期过滤：date >= date_add(today(), -90) 表示最近90天
   - 也可以在 HAVING 中过滤：HAVING max(date) < date_add(today(), -30)
5. 支持常见聚合：sum(number), sum(position), count(*), max(date), min(date)
6. 排序：ORDER BY total DESC 表示从大到小
7. 返回的查询必须是单行或多行文本，但不能使用代码块符号

可用账户示例：{sample_accounts}

示例查询：
- 最近三个月支出（90天）：
SELECT account, sum(position) AS total
FROM postings
WHERE account ~ '^Expenses' AND date >= date_add(today(), -90)
GROUP BY account
ORDER BY total DESC

- 按月统计支出：
SELECT year, month, sum(position) AS total
FROM postings
WHERE account ~ '^Expenses'
GROUP BY year, month
ORDER BY year DESC, month DESC

- 30天未更新的资产账户：
SELECT account, sum(position) AS balance, max(date) AS last_update
FROM postings
WHERE account ~ '^Assets'
GROUP BY account
HAVING max(date) < date_add(today(), -30)
ORDER BY last_update

只返回BQL语句，不要解释。"""
            
            # BQL查询生成和执行 - 带重试机制
            max_bql_retries = 5
            generated_bql = None
            query_result = None
            
            for attempt in range(max_bql_retries):
                try:
                    if attempt == 0:
                        # 首次生成
                        user_prompt = f"用户查询：{user_query}\n\n请生成对应的BQL查询语句："
                        prompt = f"{system_prompt}\n\n{user_prompt}"
                    else:
                        # 重试时提供错误信息
                        last_error = query_result.get("error", "未知错误") if query_result else "查询执行失败"
                        retry_prompt = (
                            f"用户原始需求：{user_query}\n"
                            f"先前生成的BQL：{generated_bql}\n"
                            f"执行错误：{last_error}\n\n"
                            "请根据错误信息修正BQL，确保：\n"
                            "1. 使用 FROM postings\n"
                            "2. 日期比较使用 date_add(today(), -N) 函数，例如 date >= date_add(today(), -90)\n"
                            "3. 不要使用字符串直接比较日期，必须使用 date_add 函数\n"
                            "4. 字段名正确（account, date, year, month, position等）\n"
                            "5. 语法正确\n\n"
                            "返回修正后的BQL语句："
                        )
                        prompt = f"{system_prompt}\n\n{retry_prompt}"
                    
                    logger.info(f"BQL生成尝试 {attempt + 1}/{max_bql_retries}")
                    response = requests.post(
                        f"{ollama_url}/api/generate",
                        json={
                            "model": ollama_model,
                            "prompt": prompt,
                            "stream": False,
                            "options": {
                                "temperature": 0.2 if attempt > 0 else 0.3,  # 重试时降低温度
                                "top_p": 0.9,
                                "num_predict": 200
                            }
                        },
                        timeout=120
                    )
                    response.raise_for_status()
                    result = response.json()
                    generated_bql = result.get('response', '').strip()
                    
                    # 清理BQL语句
                    if generated_bql.startswith('```'):
                        lines = generated_bql.split('\n')
                        generated_bql = '\n'.join([l for l in lines if not l.strip().startswith('```')])
                    generated_bql = generated_bql.strip()
                    
                    if not generated_bql:
                        logger.warning(f"BQL生成为空，尝试 {attempt + 1}/{max_bql_retries}")
                        continue
                    
                    # 执行BQL查询
                    query_result = context.execute_bql(generated_bql)
                    
                    if query_result.get('success'):
                        logger.info(f"BQL查询成功，尝试 {attempt + 1}/{max_bql_retries}")
                        break
                    else:
                        logger.warning(f"BQL查询失败（尝试 {attempt + 1}/{max_bql_retries}）: {query_result.get('error')}")
                        if attempt == max_bql_retries - 1:
                            # 最后一次尝试失败
                            return jsonify({
                                'success': False,
                                'error': f'BQL查询执行失败（已重试{max_bql_retries}次）: {query_result.get("error", "未知错误")}',
                                'generated_bql': generated_bql
                            }), 400
                
                except requests.exceptions.RequestException as e:
                    logger.error(f"Ollama API调用失败（尝试 {attempt + 1}/{max_bql_retries}）: {e}")
                    if attempt == max_bql_retries - 1:
                        return jsonify({
                            'success': False,
                            'error': f'Ollama服务不可用: {str(e)}'
                        }), 500
                    continue
                except Exception as e:
                    logger.error(f"BQL处理异常（尝试 {attempt + 1}/{max_bql_retries}）: {e}", exc_info=True)
                    if attempt == max_bql_retries - 1:
                        return jsonify({
                            'success': False,
                            'error': f'处理BQL时发生错误: {str(e)}'
                        }), 500
                    continue
            
            if not query_result or not query_result.get('success'):
                return jsonify({
                    'success': False,
                    'error': f'BQL查询执行失败: {query_result.get("error", "未知错误") if query_result else "无法生成有效查询"}',
                    'generated_bql': generated_bql
                }), 400
            
            # 调用Ollama生成ECharts配置 - 带重试机制
            chart_data = {
                'columns': query_result.get('columns', []),
                'rows': query_result.get('rows', []),
                'row_count': query_result.get('row_count', 0)
            }
            
            max_chart_retries = 5
            chart_config = None
            
            for attempt in range(max_chart_retries):
                try:
                    if attempt == 0:
                        # 首次生成
                        chart_prompt = f"""生成ECharts配置JSON。

列：{', '.join(chart_data['columns'])}
行数：{chart_data['row_count']}
数据示例：{json_lib.dumps(chart_data['rows'][:5], ensure_ascii=False)}

要求：
1. 返回有效的JSON对象，不要包含代码块标记
2. 必须是可以直接解析的JSON格式
3. 包含title、tooltip、xAxis、yAxis、series等基本结构
4. 根据数据类型选择合适的图表类型（bar、line、pie等）

返回JSON配置："""
                    else:
                        # 重试时提供错误信息
                        last_error = "JSON解析失败" if attempt > 0 else "格式错误"
                        chart_prompt = f"""之前生成的JSON配置无法解析，错误：{last_error}

请重新生成有效的ECharts JSON配置。

列：{', '.join(chart_data['columns'])}
行数：{chart_data['row_count']}
数据示例：{json_lib.dumps(chart_data['rows'][:5], ensure_ascii=False)}

重要：必须返回纯JSON格式，不要包含```json或```标记，不要有额外解释文字，只返回JSON对象。"""
                    
                    logger.info(f"ECharts配置生成尝试 {attempt + 1}/{max_chart_retries}")
                    chart_response = requests.post(
                        f"{ollama_url}/api/generate",
                        json={
                            "model": ollama_model,
                            "prompt": chart_prompt,
                            "stream": False,
                            "options": {
                                "temperature": 0.1,  # 降低温度以确保JSON格式正确
                                "top_p": 0.9,
                                "num_predict": 500
                            }
                        },
                        timeout=120
                    )
                    chart_response.raise_for_status()
                    chart_result = chart_response.json()
                    chart_config_str = chart_result.get('response', '').strip()
                    
                    # 清理JSON字符串
                    if chart_config_str.startswith('```'):
                        lines = chart_config_str.split('\n')
                        # 移除代码块标记行
                        chart_config_str = '\n'.join([l for l in lines if not l.strip().startswith('```')])
                    chart_config_str = chart_config_str.strip()
                    
                    # 尝试提取JSON（如果包含在文本中）
                    if '{' in chart_config_str:
                        start_idx = chart_config_str.find('{')
                        end_idx = chart_config_str.rfind('}') + 1
                        if end_idx > start_idx:
                            chart_config_str = chart_config_str[start_idx:end_idx]
                    
                    # 解析JSON
                    try:
                        chart_config = json_lib.loads(chart_config_str)
                        # 验证是字典类型
                        if isinstance(chart_config, dict):
                            logger.info(f"ECharts配置生成成功，尝试 {attempt + 1}/{max_chart_retries}")
                            break
                        else:
                            raise json_lib.JSONDecodeError("不是有效的JSON对象", chart_config_str, 0)
                    except json_lib.JSONDecodeError as json_err:
                        logger.warning(f"ECharts JSON解析失败（尝试 {attempt + 1}/{max_chart_retries}）: {json_err}")
                        if attempt == max_chart_retries - 1:
                            # 最后一次尝试失败，使用默认配置
                            logger.warning("所有ECharts生成尝试失败，使用默认配置")
                            chart_config = self._generate_default_chart_config(chart_data)
                            break
                        continue
                
                except requests.exceptions.RequestException as e:
                    logger.error(f"Ollama API调用失败（尝试 {attempt + 1}/{max_chart_retries}）: {e}")
                    if attempt == max_chart_retries - 1:
                        logger.warning("ECharts生成API调用失败，使用默认配置")
                        chart_config = self._generate_default_chart_config(chart_data)
                        break
                    continue
                except Exception as e:
                    logger.error(f"ECharts处理异常（尝试 {attempt + 1}/{max_chart_retries}）: {e}", exc_info=True)
                    if attempt == max_chart_retries - 1:
                        logger.warning("ECharts处理异常，使用默认配置")
                        chart_config = self._generate_default_chart_config(chart_data)
                        break
                    continue
            
            # 确保chart_config不为None
            if chart_config is None:
                chart_config = self._generate_default_chart_config(chart_data)
            
            # 将数据填充到图表配置中
            chart_config = self._populate_chart_data(chart_config, chart_data)
            
            return jsonify({
                'success': True,
                'data': {
                    'generated_bql': generated_bql,
                    'query_result': query_result,
                    'chart_config': chart_config
                }
            })
                
        except Exception as e:
            import traceback
            error_trace = traceback.format_exc()
            logger.error(f"AI查询处理失败: {e}\n{error_trace}", exc_info=True)
            return jsonify({
                'success': False,
                'error': str(e),
                'traceback': error_trace
            }), 500

    def _safe_to_float(self, value):
        """安全地将值转换为浮点数，处理字典格式的position"""
        if value is None:
            return 0.0

        # 如果是字典（例如 {'USD': Decimal('100.00')}）
        if isinstance(value, dict):
            # 获取第一个货币的值
            for currency, amount in value.items():
                try:
                    return float(amount)
                except (ValueError, TypeError):
                    continue
            return 0.0

        # 如果是字符串表示的字典
        if isinstance(value, str) and value.startswith('{'):
            try:
                # 尝试用正则提取数字
                import re
                # 匹配 Decimal('数字') 或直接的数字
                match = re.search(r"Decimal\(['\"]([0-9.-]+)['\"]\)|['\"]([0-9.-]+)['\"]|:\s*([0-9.-]+)", value)
                if match:
                    # 获取第一个匹配的组
                    num_str = match.group(1) or match.group(2) or match.group(3)
                    if num_str:
                        return float(num_str)
            except (ValueError, AttributeError):
                pass

            # 备用方案：尝试 ast.literal_eval
            try:
                import ast
                parsed = ast.literal_eval(value)
                if isinstance(parsed, dict):
                    for currency, amount in parsed.items():
                        try:
                            return float(amount)
                        except (ValueError, TypeError):
                            continue
            except (ValueError, SyntaxError):
                pass
            return 0.0

        # 直接尝试转换为浮点数
        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0

    def _generate_default_chart_config(self, chart_data):
        """生成默认的ECharts配置"""
        columns = chart_data.get('columns', [])
        rows = chart_data.get('rows', [])

        if not columns or not rows:
            return {
                "title": {"text": "数据可视化", "left": "center"},
                "tooltip": {"trigger": "axis"},
                "xAxis": {"type": "category", "data": []},
                "yAxis": {"type": "value"},
                "series": [{"type": "bar", "data": []}]
            }

        # 尝试识别数值列和分类列
        numeric_cols = []
        category_cols = []

        for i, col in enumerate(columns):
            try:
                sample_values = [row[i] for row in rows[:5] if i < len(row)]
                if sample_values:
                    self._safe_to_float(sample_values[0])
                    numeric_cols.append((i, col))
                else:
                    category_cols.append((i, col))
            except (ValueError, IndexError):
                category_cols.append((i, col))

        x_idx = category_cols[0][0] if category_cols else 0
        y_idx = numeric_cols[0][0] if numeric_cols else (1 if len(columns) > 1 else 0)

        return {
            "title": {"text": "数据可视化", "left": "center"},
            "tooltip": {"trigger": "axis"},
            "xAxis": {
                "type": "category",
                "data": [str(row[x_idx]) if x_idx < len(row) else '' for row in rows[:20]]
            },
            "yAxis": {"type": "value"},
            "series": [{
                "type": "bar",
                "data": [self._safe_to_float(row[y_idx]) if y_idx < len(row) else 0 for row in rows[:20]]
            }]
        }

    def _populate_chart_data(self, chart_config, chart_data):
        """将实际数据填充到图表配置中"""
        columns = chart_data.get('columns', [])
        rows = chart_data.get('rows', [])

        if not columns or not rows:
            return chart_config

        if 'xAxis' in chart_config and isinstance(chart_config['xAxis'], dict):
            if 'data' in chart_config['xAxis'] and not chart_config['xAxis']['data']:
                chart_config['xAxis']['data'] = [str(row[0]) for row in rows[:50]]

        if 'series' in chart_config and isinstance(chart_config['series'], list):
            for series in chart_config['series']:
                if 'data' in series:
                    y_idx = 1 if len(columns) > 1 else 0
                    series['data'] = [self._safe_to_float(row[y_idx]) if y_idx < len(row) else 0 for row in rows[:50]]

        return chart_config
