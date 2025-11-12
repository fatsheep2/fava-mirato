"""模板市场加载与查询执行"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Dict, Any

from fava.core.query import QueryResultTable, QueryResultText

from .template_dsl import TemplateDefinition, load_templates_from_directory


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
        entries = ledger.all_entries[0]
        results: Dict[str, QueryResult] = {}
        for query_def in template.queries:
            query_result = ledger.query_shell.execute_query_serialised(entries, query_def.bql)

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
                columns = [col.name for col in query_result.types]
                rows = [
                    ["" if cell is None else str(cell) for cell in row]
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
    ) -> str:
        output = text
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

        return output


__all__ = ["MarketTemplateEngine", "QueryResult"]
