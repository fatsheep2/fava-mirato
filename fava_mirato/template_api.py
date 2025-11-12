"""模板 API - 提供给模板开发者的基类和上下文"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from fava.core import FavaLedger

logger = logging.getLogger(__name__)


class TemplateContext:
    """
    模板运行时上下文

    提供给模板 handler 访问 Beancount 数据和执行查询的接口
    """

    def __init__(self, ledger: FavaLedger):
        """
        初始化上下文

        Args:
            ledger: Fava ledger 实例
        """
        self.ledger = ledger
        self._accounts_cache: Optional[List[Dict[str, Any]]] = None
        self._commodities_cache: Optional[List[str]] = None

    def get_accounts(self) -> List[Dict[str, Any]]:
        """
        获取所有账户信息

        Returns:
            账户列表，每个账户包含 name, type, depth 等信息
        """
        if self._accounts_cache is not None:
            return self._accounts_cache

        from beancount.core import realization
        from beancount.core.data import Open, Close

        entries, _, _ = self.ledger.all_entries
        accounts = []

        # 构建账户树
        root = realization.realize(entries)

        def traverse(node):
            if node.account:
                full_path = node.account
                parts = full_path.split(":")
                account_type = parts[0] if parts else "Unknown"

                accounts.append(
                    {
                        "name": full_path,
                        "type": account_type,
                        "depth": len(parts) - 1,
                        "has_children": bool(node.children),
                    }
                )

            for child in node.children.values():
                traverse(child)

        traverse(root)
        accounts.sort(key=lambda x: x["name"])

        self._accounts_cache = accounts
        return accounts

    def get_commodities(self) -> List[str]:
        """
        获取所有商品/货币

        Returns:
            商品列表
        """
        if self._commodities_cache is not None:
            return self._commodities_cache

        from beancount.core.data import Commodity

        entries, _, _ = self.ledger.all_entries
        commodities = set()

        for entry in entries:
            if isinstance(entry, Commodity):
                commodities.add(entry.currency)

        self._commodities_cache = sorted(list(commodities))
        return self._commodities_cache

    def execute_bql(self, bql_query: str) -> Dict[str, Any]:
        """
        执行 BQL 查询

        Args:
            bql_query: BQL 查询语句

        Returns:
            查询结果，格式为:
            {
                "success": bool,
                "columns": List[str],
                "rows": List[List[str]],
                "row_count": int,
                "error": Optional[str]
            }
        """
        from fava.core.query import QueryResultTable, QueryResultText

        try:
            entries = self.ledger.all_entries[0]
            query_result = self.ledger.query_shell.execute_query_serialised(
                entries, bql_query
            )

            # 处理文本结果
            if isinstance(query_result, QueryResultText):
                lines = [line for line in query_result.contents.splitlines() if line]
                rows = [[line] for line in lines]
                return {
                    "success": True,
                    "columns": ["result"],
                    "rows": rows,
                    "row_count": len(rows),
                }

            # 处理表格结果
            if isinstance(query_result, QueryResultTable):
                columns = [col.name for col in query_result.types]
                rows = [
                    ["" if cell is None else str(cell) for cell in row]
                    for row in query_result.rows
                ]
                return {
                    "success": True,
                    "columns": columns,
                    "rows": rows,
                    "row_count": len(rows),
                }

            # 其他类型
            return {
                "success": True,
                "columns": [],
                "rows": [],
                "row_count": 0,
            }

        except Exception as e:
            logger.error(f"BQL execution failed: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "columns": [],
                "rows": [],
                "row_count": 0,
            }

    def validate_bql(self, bql_query: str) -> Dict[str, Any]:
        """
        验证 BQL 查询（不执行，只检查语法）

        Args:
            bql_query: BQL 查询语句

        Returns:
            验证结果，格式为:
            {
                "valid": bool,
                "error": Optional[str]
            }
        """
        try:
            # 尝试执行查询来验证
            result = self.execute_bql(bql_query)
            return {
                "valid": result["success"],
                "error": result.get("error"),
            }
        except Exception as e:
            return {
                "valid": False,
                "error": str(e),
            }

    def get_date_range(self) -> Dict[str, Any]:
        """
        获取账本的日期范围

        Returns:
            日期范围，格式为:
            {
                "start": str,  # YYYY-MM-DD
                "end": str     # YYYY-MM-DD
            }
        """
        entries, _, _ = self.ledger.all_entries

        if not entries:
            return {"start": None, "end": None}

        start_date = entries[0].date
        end_date = entries[-1].date

        return {
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
        }

    def clear_cache(self) -> None:
        """清除缓存"""
        self._accounts_cache = None
        self._commodities_cache = None


class TemplateHandler(ABC):
    """
    模板 Handler 基类

    自定义模板需要继承此类并实现相应方法
    """

    def __init__(self):
        """初始化 handler"""
        pass

    def check_dependencies(self) -> Dict[str, Any]:
        """
        检查模板依赖是否满足

        子类应该重写此方法来检查特定依赖

        Returns:
            依赖检查结果，格式为:
            {
                "available": bool,
                "error": Optional[str],
                "missing": Optional[List[str]]
            }
        """
        return {"available": True}

    @abstractmethod
    async def handle_request(
        self, user_input: Dict[str, Any], context: TemplateContext
    ) -> Dict[str, Any]:
        """
        处理用户请求（必须实现）

        Args:
            user_input: 用户输入的表单数据
            context: 运行时上下文，提供访问 ledger 的接口

        Returns:
            渲染结果，会被用于填充模板的 layout

        Example:
            {
                "generated_bql": "SELECT ...",
                "query_result": {...},
                "chart_type": "bar",
                "has_result": True
            }
        """
        raise NotImplementedError("Subclasses must implement handle_request")

    def on_template_load(self) -> None:
        """
        模板加载时的回调（可选）

        可以用于初始化资源、预加载数据等
        """
        pass

    def on_template_unload(self) -> None:
        """
        模板卸载时的回调（可选）

        可以用于清理资源
        """
        pass


class BaseTemplateHandler(TemplateHandler):
    """
    简单的模板 Handler 实现

    可以直接使用或继承
    """

    async def handle_request(
        self, user_input: Dict[str, Any], context: TemplateContext
    ) -> Dict[str, Any]:
        """
        默认实现：直接执行用户提供的 BQL 查询

        适用于简单的交互式模板
        """
        bql_query = user_input.get("query", "")

        if not bql_query:
            return {
                "error": "No query provided",
                "has_result": False,
            }

        # 执行查询
        result = context.execute_bql(bql_query)

        if not result["success"]:
            return {
                "error": result.get("error", "Query failed"),
                "has_result": False,
            }

        return {
            "query_result": result,
            "has_result": True,
        }
