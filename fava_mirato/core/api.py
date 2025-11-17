"""模板 API - 提供给模板开发者的基类和上下文"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, TYPE_CHECKING, Callable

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
        self._price_map_cache: Optional[Any] = None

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

        # all_entries 可能是元组或列表，需要安全解包
        all_entries = self.ledger.all_entries
        if isinstance(all_entries, tuple):
            entries = all_entries[0] if len(all_entries) > 0 else []
        else:
            entries = all_entries if all_entries else []
        accounts = []

        # 构建账户树
        root = realization.realize(entries)

        def traverse(node):
            if node.account:
                full_path = node.account
                parts = full_path.split(":")
                account_type = parts[0] if parts else "Unknown"

                # 检查是否有子节点
                has_children = False
                if hasattr(node, 'children'):
                    has_children = bool(node.children)
                elif hasattr(node, 'get_children'):
                    has_children = bool(node.get_children())

                accounts.append(
                    {
                        "name": full_path,
                        "type": account_type,
                        "depth": len(parts) - 1,
                        "has_children": has_children,
                    }
                )

            # 遍历子节点
            children = []
            if hasattr(node, 'children'):
                children = node.children.values() if isinstance(node.children, dict) else node.children
            elif hasattr(node, 'get_children'):
                children = node.get_children()
            
            for child in children:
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

        # all_entries 可能是元组或列表，需要安全解包
        all_entries = self.ledger.all_entries
        if isinstance(all_entries, tuple):
            entries = all_entries[0] if len(all_entries) > 0 else []
        else:
            entries = all_entries if all_entries else []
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
            # all_entries 可能是元组或列表，需要安全解包
            all_entries = self.ledger.all_entries
            if isinstance(all_entries, tuple):
                entries = all_entries[0] if len(all_entries) > 0 else []
            else:
                entries = all_entries if all_entries else []
            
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
                # 处理QueryResultTable的types字段
                # types可能是元组列表，格式为 (name, type) 或只是列名列表
                if query_result.types:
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
        # all_entries 可能是元组或列表，需要安全解包
        all_entries = self.ledger.all_entries
        if isinstance(all_entries, tuple):
            entries = all_entries[0] if len(all_entries) > 0 else []
        else:
            entries = all_entries if all_entries else []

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
        self._price_map_cache = None

    def get_price_map(self) -> Any:
        """
        获取价格映射表

        Returns:
            价格映射表，用于货币转换
        """
        if self._price_map_cache is not None:
            return self._price_map_cache

        from beancount.core import prices

        # all_entries 可能是元组或列表，需要安全解包
        all_entries = self.ledger.all_entries
        if isinstance(all_entries, tuple):
            entries = all_entries[0] if len(all_entries) > 0 else []
        else:
            entries = all_entries if all_entries else []

        self._price_map_cache = prices.build_price_map(entries)
        return self._price_map_cache

    def convert_amount(
        self,
        amount_value: float,
        from_currency: str,
        to_currency: str,
        date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        转换金额到目标货币

        Args:
            amount_value: 金额数值
            from_currency: 源货币
            to_currency: 目标货币
            date: 转换日期(YYYY-MM-DD)，None表示使用最新汇率

        Returns:
            转换结果，格式为:
            {
                "success": bool,
                "original_amount": float,
                "original_currency": str,
                "converted_amount": float,
                "converted_currency": str,
                "rate": float,
                "date": str,
                "error": Optional[str]
            }
        """
        from beancount.core import amount, convert
        from decimal import Decimal
        import datetime

        try:
            # 如果源货币和目标货币相同，直接返回
            if from_currency == to_currency:
                return {
                    "success": True,
                    "original_amount": amount_value,
                    "original_currency": from_currency,
                    "converted_amount": amount_value,
                    "converted_currency": to_currency,
                    "rate": 1.0,
                    "date": date or "N/A",
                }

            # 转换日期格式
            conversion_date = None
            if date:
                try:
                    conversion_date = datetime.datetime.strptime(date, "%Y-%m-%d").date()
                except ValueError:
                    logger.warning(f"Invalid date format: {date}")

            # 创建金额对象
            amt = amount.Amount(Decimal(str(amount_value)), from_currency)

            # 获取价格映射
            price_map = self.get_price_map()

            # 执行转换
            converted = convert.convert_amount(
                amt,
                to_currency,
                price_map,
                date=conversion_date
            )

            # 检查是否转换成功
            if converted.currency != to_currency:
                return {
                    "success": False,
                    "original_amount": amount_value,
                    "original_currency": from_currency,
                    "error": f"No price found for {from_currency} -> {to_currency}",
                }

            # 计算汇率
            rate = float(converted.number) / amount_value if amount_value != 0 else 0

            return {
                "success": True,
                "original_amount": amount_value,
                "original_currency": from_currency,
                "converted_amount": float(converted.number),
                "converted_currency": converted.currency,
                "rate": rate,
                "date": str(conversion_date) if conversion_date else "latest",
            }

        except Exception as e:
            logger.error(f"Currency conversion failed: {e}", exc_info=True)
            return {
                "success": False,
                "original_amount": amount_value,
                "original_currency": from_currency,
                "error": str(e),
            }

    def convert_query_result(
        self,
        query_result: Dict[str, Any],
        target_currency: str,
        amount_column: str = "total",
        currency_column: Optional[str] = None,
        date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        转换查询结果中的金额到目标货币

        适用场景：
        1. 查询结果包含多个币种的金额
        2. 需要统一换算为一个目标货币

        Args:
            query_result: 查询结果 (来自execute_bql)
            target_currency: 目标货币
            amount_column: 金额列名
            currency_column: 货币列名（如果为None，从金额列中推断）
            date: 转换日期

        Returns:
            转换后的查询结果，添加converted_amount列
        """
        if not query_result.get("success"):
            return query_result

        try:
            columns = query_result.get("columns", [])
            rows = query_result.get("rows", [])

            # 查找金额列和货币列的索引
            amount_idx = columns.index(amount_column) if amount_column in columns else -1
            currency_idx = columns.index(currency_column) if currency_column and currency_column in columns else -1

            if amount_idx == -1:
                return {
                    **query_result,
                    "conversion_error": f"Column '{amount_column}' not found"
                }

            # 添加转换后的列
            new_columns = columns + [f"{amount_column}_converted", "converted_currency"]
            new_rows = []

            for row in rows:
                new_row = list(row)

                # 提取金额和货币
                amount_str = str(row[amount_idx]) if amount_idx < len(row) else "0"

                # 从金额字符串中提取数值和货币
                import re
                from decimal import Decimal

                # 尝试解析金额
                parsed_amount = 0.0
                parsed_currency = target_currency

                # 如果有独立的货币列
                if currency_idx != -1 and currency_idx < len(row):
                    parsed_currency = str(row[currency_idx])
                    try:
                        parsed_amount = float(Decimal(amount_str))
                    except:
                        parsed_amount = 0.0
                else:
                    # 从金额字符串解析 (例如 "100.00 USD")
                    match = re.match(r"([0-9.-]+)\s*([A-Z]+)", amount_str.strip())
                    if match:
                        parsed_amount = float(Decimal(match.group(1)))
                        parsed_currency = match.group(2)
                    else:
                        try:
                            parsed_amount = float(Decimal(amount_str))
                        except:
                            parsed_amount = 0.0

                # 执行转换
                conversion_result = self.convert_amount(
                    parsed_amount,
                    parsed_currency,
                    target_currency,
                    date
                )

                if conversion_result["success"]:
                    new_row.append(str(conversion_result["converted_amount"]))
                    new_row.append(conversion_result["converted_currency"])
                else:
                    new_row.append("N/A")
                    new_row.append("N/A")

                new_rows.append(new_row)

            return {
                **query_result,
                "columns": new_columns,
                "rows": new_rows,
                "row_count": len(new_rows),
                "converted_to": target_currency
            }

        except Exception as e:
            logger.error(f"Query result conversion failed: {e}", exc_info=True)
            return {
                **query_result,
                "conversion_error": str(e)
            }


class TemplateHandler(ABC):
    """
    模板 Handler 基类

    自定义模板需要继承此类并实现相应方法
    """

    def __init__(self):
        """初始化 handler"""
        self._routes: List[Dict[str, Any]] = []

    def register_route(self, path: str, handler, methods: List[str] = None):
        """
        注册模板路由
        
        Args:
            path: 路由路径（相对于 /mirato/api/templates/{template_id}/）
            handler: 路由处理函数
            methods: HTTP方法列表，默认为 ['GET', 'POST']
        """
        if methods is None:
            methods = ['GET', 'POST']
        self._routes.append({
            'path': path,
            'handler': handler,
            'methods': methods
        })

    def get_routes(self) -> List[Dict[str, Any]]:
        """获取注册的路由列表"""
        return self._routes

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
