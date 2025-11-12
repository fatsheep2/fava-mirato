"""模板加载器 - 加载和验证模板文件"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, Optional, Any
from dataclasses import dataclass

from .template_dsl import TemplateDefinition, load_template
from .template_registry import TemplateMetadata

logger = logging.getLogger(__name__)


@dataclass
class LoadedTemplate:
    """加载的模板（包含元数据和定义）"""

    metadata: TemplateMetadata
    definition: TemplateDefinition
    handler: Optional[Any] = None  # TemplateHandler 实例


@dataclass
class ValidationResult:
    """模板验证结果"""

    valid: bool
    errors: list[str]
    warnings: list[str]

    def add_error(self, message: str) -> None:
        """添加错误"""
        self.errors.append(message)
        self.valid = False

    def add_warning(self, message: str) -> None:
        """添加警告"""
        self.warnings.append(message)


class TemplateLoader:
    """模板加载器"""

    def __init__(self):
        """初始化模板加载器"""
        self._template_cache: Dict[str, LoadedTemplate] = {}
        self._handler_cache: Dict[str, Any] = {}

    def load(
        self, template_id: str, metadata: TemplateMetadata
    ) -> Optional[LoadedTemplate]:
        """
        加载模板

        Args:
            template_id: 模板 ID
            metadata: 模板元数据

        Returns:
            加载的模板，如果失败返回 None
        """
        # 检查缓存
        if template_id in self._template_cache:
            return self._template_cache[template_id]

        try:
            # 确定模板文件路径
            if not metadata.local_path:
                logger.error(f"Template {template_id} has no local path")
                return None

            # 加载模板定义
            definition = self._load_definition(metadata.local_path)
            if not definition:
                return None

            # 加载自定义 handler（如果存在）
            handler = None
            if metadata.capabilities.get("needs_user_input") or metadata.capabilities.get(
                "generates_dynamic_queries"
            ):
                handler = self._load_handler(template_id, metadata.local_path)

            # 创建加载的模板
            loaded = LoadedTemplate(
                metadata=metadata, definition=definition, handler=handler
            )

            # 缓存
            self._template_cache[template_id] = loaded

            logger.info(f"Successfully loaded template {template_id}")
            return loaded

        except Exception as e:
            logger.error(f"Failed to load template {template_id}: {e}", exc_info=True)
            return None

    def _load_definition(self, local_path: Path) -> Optional[TemplateDefinition]:
        """加载模板定义"""
        # 情况 1: 单个 JSON 文件（简单模板）
        if local_path.is_file() and local_path.suffix == ".json":
            try:
                return load_template(local_path)
            except Exception as e:
                logger.error(f"Failed to load template from {local_path}: {e}")
                return None

        # 情况 2: 目录（包含 template.json）
        if local_path.is_dir():
            template_json = local_path / "template.json"
            if template_json.exists():
                try:
                    return load_template(template_json)
                except Exception as e:
                    logger.error(f"Failed to load template from {template_json}: {e}")
                    return None

        logger.error(f"No valid template definition found at {local_path}")
        return None

    def _load_handler(
        self, template_id: str, local_path: Path
    ) -> Optional[Any]:
        """
        加载自定义 handler

        Args:
            template_id: 模板 ID
            local_path: 模板本地路径

        Returns:
            Handler 实例，如果不存在返回 None
        """
        # 检查缓存
        if template_id in self._handler_cache:
            return self._handler_cache[template_id]

        # 只有目录格式的模板才可能有 handler.py
        if not local_path.is_dir():
            return None

        handler_path = local_path / "handler.py"
        if not handler_path.exists():
            return None

        try:
            # 动态导入 handler 模块
            import importlib.util

            spec = importlib.util.spec_from_file_location(
                f"fava_mirato_template_{template_id}", handler_path
            )
            if not spec or not spec.loader:
                logger.error(f"Failed to load handler spec from {handler_path}")
                return None

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # 查找 TemplateHandler 的子类
            from .template_api import TemplateHandler

            handler_class = None
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (
                    isinstance(attr, type)
                    and issubclass(attr, TemplateHandler)
                    and attr is not TemplateHandler
                ):
                    handler_class = attr
                    break

            if not handler_class:
                logger.warning(
                    f"No TemplateHandler subclass found in {handler_path}"
                )
                return None

            # 实例化 handler
            handler = handler_class()
            self._handler_cache[template_id] = handler

            logger.info(f"Successfully loaded handler for template {template_id}")
            return handler

        except Exception as e:
            logger.error(
                f"Failed to load handler from {handler_path}: {e}", exc_info=True
            )
            return None

    def validate(self, loaded: LoadedTemplate) -> ValidationResult:
        """
        验证模板

        Args:
            loaded: 加载的模板

        Returns:
            验证结果
        """
        result = ValidationResult(valid=True, errors=[], warnings=[])

        # 验证基本字段
        if not loaded.definition.id:
            result.add_error("Template ID is required")

        if not loaded.definition.title:
            result.add_error("Template title is required")

        # 验证查询
        for query in loaded.definition.queries:
            if not query.name:
                result.add_error("Query name is required")
            if not query.bql:
                result.add_error(f"Query '{query.name}' has no BQL")

        # 验证布局组件
        if not loaded.definition.layout:
            result.add_warning("Template has no layout components")

        for i, component in enumerate(loaded.definition.layout):
            if component.type == "chart":
                # 图表组件必须有 query
                if not component.query:
                    result.add_error(
                        f"Chart component at index {i} has no query reference"
                    )
                # 检查 query 是否存在
                elif component.query not in loaded.definition.query_map:
                    result.add_error(
                        f"Chart component references undefined query: {component.query}"
                    )

            elif component.type == "table":
                # 表格组件必须有 query
                if not component.query:
                    result.add_error(
                        f"Table component at index {i} has no query reference"
                    )
                elif component.query not in loaded.definition.query_map:
                    result.add_error(
                        f"Table component references undefined query: {component.query}"
                    )

        # 如果模板需要用户输入，检查是否有 handler
        if loaded.metadata.capabilities.get("needs_user_input"):
            if not loaded.handler:
                result.add_warning(
                    "Template requires user input but has no handler"
                )

        return result

    def reload(self, template_id: str, metadata: TemplateMetadata) -> Optional[LoadedTemplate]:
        """
        重新加载模板（清除缓存）

        Args:
            template_id: 模板 ID
            metadata: 模板元数据

        Returns:
            重新加载的模板
        """
        # 清除缓存
        if template_id in self._template_cache:
            del self._template_cache[template_id]
        if template_id in self._handler_cache:
            del self._handler_cache[template_id]

        # 重新加载
        return self.load(template_id, metadata)

    def clear_cache(self) -> None:
        """清除所有缓存"""
        self._template_cache.clear()
        self._handler_cache.clear()
