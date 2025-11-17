"""模板 DSL 定义与解析"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional
import json


ComponentType = Literal["text", "metric", "chart", "table", "form", "alert", "loading", "code_block", "grid", "card", "row", "custom"]
ChartType = Literal["line", "bar", "pie", "area", "scatter"]
TemplateType = Literal["static", "interactive"]
CurrencyDisplayMode = Literal["group_by_currency", "convert_to_base", "hybrid"]


@dataclass
class CurrencyDisplayConfig:
    """
    货币显示配置

    控制模板中如何显示多币种数据
    """
    mode: CurrencyDisplayMode = "hybrid"
    base_currency: str = "CNY"
    show_breakdown: bool = True  # 是否显示币种明细
    show_converted_total: bool = True  # 是否显示转换后的总和


@dataclass
class QueryDefinition:
    """BQL 查询定义"""

    name: str
    bql: str
    description: Optional[str] = None


@dataclass
class TextBlock:
    """文本组件，支持占位符渲染"""

    type: Literal["text"] = "text"
    content: str = ""
    variant: Literal["normal", "muted", "info", "warning"] = "normal"
    show_when: Optional[str] = None  # 条件显示表达式


@dataclass
class MetricBlock:
    """指标组件"""

    type: Literal["metric"] = "metric"
    title: str = ""
    value: str = ""
    helper: Optional[str] = None


@dataclass
class ChartBlock:
    """图表组件定义"""

    type: Literal["chart"] = "chart"
    chart_type: ChartType = "line"
    query: str = ""
    x_key: str = ""
    y_key: str = ""
    series_key: Optional[str] = None
    options: Dict[str, Any] = field(default_factory=dict)
    height: Optional[str] = None  # 自定义图表高度，如 "500px"
    echarts_option: Optional[Dict[str, Any]] = None  # 完整的 ECharts 配置


@dataclass
class TableBlock:
    """表格组件定义"""

    type: Literal["table"] = "table"
    query: str = ""
    columns: List[str] = field(default_factory=list)
    limit: Optional[int] = None
    show_when: Optional[str] = None


@dataclass
class FormField:
    """表单字段定义"""

    name: str
    type: Literal["text", "textarea", "number", "date", "select", "checkbox"]
    label: str
    placeholder: Optional[str] = None
    required: bool = False
    default: Optional[Any] = None
    rows: Optional[int] = None  # For textarea
    options: List[Dict[str, str]] = field(default_factory=list)  # For select


@dataclass
class FormBlock:
    """表单组件"""

    type: Literal["form"] = "form"
    fields: List[FormField] = field(default_factory=list)
    submit_button: str = "Submit"
    submit_endpoint: str = ""
    source: Optional[str] = None  # Reference to input_form in template


@dataclass
class AlertBlock:
    """提示框组件"""

    type: Literal["alert"] = "alert"
    variant: Literal["info", "warning", "error", "success"] = "info"
    content: str = ""
    show_when: Optional[str] = None


@dataclass
class LoadingBlock:
    """加载状态组件"""

    type: Literal["loading"] = "loading"
    message: str = "Loading..."
    show_when: Optional[str] = None


@dataclass
class CodeBlock:
    """代码块组件"""

    type: Literal["code_block"] = "code_block"
    language: str = "sql"
    content: str = ""
    label: Optional[str] = None
    show_when: Optional[str] = None


@dataclass
class GridBlock:
    """网格布局组件"""

    type: Literal["grid"] = "grid"
    columns: int = 2
    gap: str = "1rem"
    items: List[Dict[str, Any]] = field(default_factory=list)
    show_when: Optional[str] = None


@dataclass
class CardBlock:
    """卡片组件"""

    type: Literal["card"] = "card"
    title: Optional[str] = None
    content: Optional[str] = None
    children: List[Dict[str, Any]] = field(default_factory=list)
    show_when: Optional[str] = None


@dataclass
class RowBlock:
    """行布局组件"""

    type: Literal["row"] = "row"
    children: List[Dict[str, Any]] = field(default_factory=list)
    show_when: Optional[str] = None


@dataclass
class CustomBlock:
    """自定义组件（用于模板特定的组件）"""

    type: Literal["custom"] = "custom"
    component: str = ""  # 组件名称，如 "ai-assistant"
    show_when: Optional[str] = None


Component = TextBlock | MetricBlock | ChartBlock | TableBlock | FormBlock | AlertBlock | LoadingBlock | CodeBlock | GridBlock | CardBlock | RowBlock | CustomBlock


@dataclass
class InputForm:
    """交互式模板的输入表单"""

    fields: List[FormField] = field(default_factory=list)
    submit_button: str = "Submit"
    submit_endpoint: str = ""


@dataclass
class TemplateDefinition:
    """一个完整的模板定义"""

    id: str
    title: str
    description: str
    type: TemplateType = "static"  # 模板类型
    author: Optional[str] = None
    version: str = "1.0.0"
    tags: List[str] = field(default_factory=list)
    queries: List[QueryDefinition] = field(default_factory=list)
    layout: List[Component] = field(default_factory=list)
    placeholders: Dict[str, str] = field(default_factory=dict)
    input_form: Optional[InputForm] = None  # 交互式模板的表单
    currency_config: Optional[CurrencyDisplayConfig] = None  # 货币显示配置

    @property
    def query_map(self) -> Dict[str, QueryDefinition]:
        return {query.name: query for query in self.queries}


def _load_form_field(raw: Dict[str, Any]) -> FormField:
    """加载表单字段"""
    return FormField(
        name=raw["name"],
        type=raw.get("type", "text"),
        label=raw.get("label", raw["name"]),
        placeholder=raw.get("placeholder"),
        required=raw.get("required", False),
        default=raw.get("default"),
        rows=raw.get("rows"),
        options=raw.get("options", []),
    )


def _load_component(raw: Dict[str, Any]) -> Component:
    component_type = raw.get("type")
    if component_type == "text":
        return TextBlock(
            content=raw.get("content", ""),
            variant=raw.get("variant", "normal"),
            show_when=raw.get("show_when"),
        )
    if component_type == "metric":
        return MetricBlock(
            title=raw.get("title", ""),
            value=raw.get("value", ""),
            helper=raw.get("helper"),
        )
    if component_type == "chart":
        return ChartBlock(
            chart_type=raw.get("chart_type", "line"),
            query=raw.get("query", ""),
            x_key=raw.get("x_key", ""),
            y_key=raw.get("y_key", ""),
            series_key=raw.get("series_key"),
            options=raw.get("options", {}),
            height=raw.get("height"),
            echarts_option=raw.get("echarts_option"),
        )
    if component_type == "table":
        return TableBlock(
            query=raw.get("query", ""),
            columns=raw.get("columns", []),
            limit=raw.get("limit"),
            show_when=raw.get("show_when"),
        )
    if component_type == "form":
        fields = [_load_form_field(f) for f in raw.get("fields", [])]
        return FormBlock(
            fields=fields,
            submit_button=raw.get("submit_button", "Submit"),
            submit_endpoint=raw.get("submit_endpoint", ""),
            source=raw.get("source"),
        )
    if component_type == "alert":
        return AlertBlock(
            variant=raw.get("variant", "info"),
            content=raw.get("content", ""),
            show_when=raw.get("show_when"),
        )
    if component_type == "loading":
        return LoadingBlock(
            message=raw.get("message", "Loading..."),
            show_when=raw.get("show_when"),
        )
    if component_type == "code_block":
        return CodeBlock(
            language=raw.get("language", "sql"),
            content=raw.get("content", ""),
            label=raw.get("label"),
            show_when=raw.get("show_when"),
        )
    if component_type == "grid":
        return GridBlock(
            columns=raw.get("columns", 2),
            gap=raw.get("gap", "1rem"),
            items=raw.get("items", []),
            show_when=raw.get("show_when"),
        )
    if component_type == "card":
        return CardBlock(
            title=raw.get("title"),
            content=raw.get("content"),
            children=raw.get("children", []),
            show_when=raw.get("show_when"),
        )
    if component_type == "row":
        return RowBlock(
            children=raw.get("children", []),
            show_when=raw.get("show_when"),
        )
    if component_type == "custom":
        return CustomBlock(
            component=raw.get("component", ""),
            show_when=raw.get("show_when"),
        )
    raise ValueError(f"未知的组件类型: {component_type}")


def load_template(path: Path) -> TemplateDefinition:
    data = json.loads(path.read_text(encoding="utf-8"))

    queries = [
        QueryDefinition(
            name=item["name"],
            bql=item["bql"],
            description=item.get("description"),
        )
        for item in data.get("queries", [])
    ]

    layout = [_load_component(item) for item in data.get("layout", [])]

    # 加载输入表单（如果是交互式模板）
    input_form = None
    if "input_form" in data:
        form_data = data["input_form"]
        fields = [_load_form_field(f) for f in form_data.get("fields", [])]
        input_form = InputForm(
            fields=fields,
            submit_button=form_data.get("submit_button", "Submit"),
            submit_endpoint=form_data.get("submit_endpoint", ""),
        )

    # 加载货币显示配置（如果存在）
    currency_config = None
    if "currency_config" in data:
        config_data = data["currency_config"]
        currency_config = CurrencyDisplayConfig(
            mode=config_data.get("mode", "hybrid"),
            base_currency=config_data.get("base_currency", "CNY"),
            show_breakdown=config_data.get("show_breakdown", True),
            show_converted_total=config_data.get("show_converted_total", True),
        )

    return TemplateDefinition(
        id=data["id"],
        title=data.get("title", data["id"]),
        description=data.get("description", ""),
        type=data.get("type", "static"),
        author=data.get("author"),
        version=data.get("version", "1.0.0"),
        tags=data.get("tags", []),
        queries=queries,
        layout=layout,
        placeholders=data.get("placeholders", {}),
        input_form=input_form,
        currency_config=currency_config,
    )


def load_templates_from_directory(directory: Path) -> Dict[str, TemplateDefinition]:
    templates: Dict[str, TemplateDefinition] = {}
    for path in directory.glob("*.json"):
        template = load_template(path)
        templates[template.id] = template
    return templates
