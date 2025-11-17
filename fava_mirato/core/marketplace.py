"""模板市场加载与查询执行"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Dict, Any

try:
    import markdown
    MARKDOWN_AVAILABLE = True
except ImportError:
    MARKDOWN_AVAILABLE = False

from fava.core.query import QueryResultTable, QueryResultText

from .dsl import TemplateDefinition, load_templates_from_directory


@dataclass
class QueryResult:
    columns: list[str]
    rows: list[list[str]]
    records: list[Dict[str, str]]


class MarketTemplateEngine:
    """负责加载模板并执行查询"""

    def __init__(self, templates_dir: Path):
        self.templates_dir = templates_dir
        self.templates: Dict[str, TemplateDefinition] = {}
        self.reload()

    def _format_cell(self, cell: Any) -> str:
        """Format a cell value for display.

        Handles Beancount Position objects (dict of currency->Decimal)
        and converts them to readable strings.
        """
        if cell is None:
            return ""

        # Check if it's a dict-like Position object (e.g., {'USD': Decimal('10')})
        if isinstance(cell, dict):
            # Format as "amount currency" for each currency
            parts = []
            for currency, amount in cell.items():
                parts.append(f"{amount} {currency}")
            return ", ".join(parts) if parts else ""

        return str(cell)

    def reload(self) -> None:
        if self.templates_dir.exists():
            self.templates = load_templates_from_directory(self.templates_dir)
        else:
            self.templates = {}

    def list_templates(self) -> list[TemplateDefinition]:
        return list(self.templates.values())

    def get_template(self, template_id: str) -> TemplateDefinition | None:
        return self.templates.get(template_id)

    def execute_queries(self, template: TemplateDefinition, ledger) -> Dict[str, QueryResult]:
        # all_entries is directly the entries list
        entries = ledger.all_entries
        results: Dict[str, QueryResult] = {}

        for query_def in template.queries:
            try:
                query_result = ledger.query_shell.execute_query_serialised(entries, query_def.bql)
            except Exception as e:
                # Query failed, return empty result
                results[query_def.name] = QueryResult(columns=[], rows=[], records=[])
                continue

            if isinstance(query_result, QueryResultText):
                lines = [line for line in query_result.contents.splitlines() if line]
                rows = [[line] for line in lines]
                records = [{"result": line} for line in lines]
                results[query_def.name] = QueryResult(
                    columns=["result"],
                    rows=rows,
                    records=records,
                )
                continue

            if isinstance(query_result, QueryResultTable):
                # 处理QueryResultTable的types字段
                # types可能是元组列表，格式为 (name, type) 或只是列名列表
                if query_result.types:
                    # 检查第一个元素的类型
                    first_type = query_result.types[0]
                    if isinstance(first_type, tuple):
                        # 如果是元组，提取名称
                        columns = [col[0] if isinstance(col, tuple) else (col.name if hasattr(col, 'name') else str(col)) for col in query_result.types]
                    elif hasattr(first_type, 'name'):
                        # 如果有name属性
                        columns = [col.name for col in query_result.types]
                    else:
                        # 否则直接使用
                        columns = [str(col) for col in query_result.types]
                else:
                    columns = []
                
                rows = [
                    [self._format_cell(cell) for cell in row]
                    for row in query_result.rows
                ]
                records = [dict(zip(columns, row)) for row in rows]
                results[query_def.name] = QueryResult(
                    columns=columns,
                    rows=rows,
                    records=records,
                )
                continue

            results[query_def.name] = QueryResult(columns=[], rows=[], records=[])
        return results

    def resolve_text(
        self,
        template: TemplateDefinition | None,
        text: str,
        query_results: Dict[str, QueryResult],
        i18n_manager=None,
        language: str = "zh_CN",
    ) -> str:
        output = text
        
        # 处理 i18n 键值替换 {{i18n.key}}
        if i18n_manager:
            i18n_pattern = re.compile(r"\{\{i18n\.([A-Za-z0-9_\.]+)\}\}")
            def replace_i18n(match: re.Match[str]) -> str:
                i18n_key = match.group(1)
                # 尝试从模板的 i18n 配置获取
                if template and hasattr(template, 'i18n') and template.i18n:
                    template_i18n = template.i18n.get(language, {})
                    if i18n_key in template_i18n:
                        return template_i18n[i18n_key]
                # 从全局 i18n 获取
                return i18n_manager.translate(i18n_key, default=match.group(0))
            output = i18n_pattern.sub(replace_i18n, output)
        
        # 处理查询结果占位符 {{query.field}}
        for key, result in query_results.items():
            if not result.records:
                continue
            record = result.records[0]
            for field, value in record.items():
                placeholder = f"{{{{{key}.{field}}}}}"
                output = output.replace(placeholder, "" if value is None else str(value))

        placeholders = template.placeholders if template else {}

        if placeholders:
            pattern = re.compile(r"#bql([A-Za-z0-9_\-./\u4e00-\u9fff]+)")

            def replace(match: re.Match[str]) -> str:
                alias = match.group(1)
                mapping = placeholders.get(alias)
                if not mapping:
                    return match.group(0)

                query_name, _, field = mapping.partition(".")
                result = query_results.get(query_name)
                if not result or not result.records:
                    return ""

                record = result.records[0]
                if field:
                    value = record.get(field, "")
                else:
                    if result.columns:
                        first_field = result.columns[0]
                        value = record.get(first_field, "")
                    else:
                        value = ""
                return "" if value is None else str(value)

            output = pattern.sub(replace, output)

        # 渲染 Markdown（如果可用）
        if MARKDOWN_AVAILABLE and self._is_markdown(output):
            try:
                md = markdown.Markdown(extensions=['extra', 'nl2br', 'sane_lists'])
                output = md.convert(output)
            except Exception:
                # Markdown 渲染失败，返回原始文本
                pass

        return output

    def _is_markdown(self, text: str) -> bool:
        """简单检测文本是否包含 Markdown 语法"""
        markdown_patterns = [
            r'^#{1,6}\s+',  # 标题
            r'\*\*.*?\*\*',  # 粗体
            r'\*.*?\*',      # 斜体
            r'\[.*?\]\(.*?\)',  # 链接
            r'^\s*[-*+]\s+',  # 列表
            r'^\s*\d+\.\s+',  # 有序列表
        ]
        for pattern in markdown_patterns:
            if re.search(pattern, text, re.MULTILINE):
                return True
        return False


__all__ = ["MarketTemplateEngine", "QueryResult"]
