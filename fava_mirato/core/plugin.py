"""Fava Mirato 插件主模块 - 重构版本"""

import logging
from pathlib import Path
from typing import Dict, List, Any, Optional

from fava.ext import FavaExtensionBase
from flask import current_app
from jinja2 import ChoiceLoader, FileSystemLoader

from fava_mirato.core.marketplace import MarketTemplateEngine
from fava_mirato.core.registry import TemplateRegistry
from fava_mirato.core.loader import TemplateLoader
from fava_mirato.core.dependencies import DependencyManager
from fava_mirato.core.api import TemplateContext

logger = logging.getLogger(__name__)


class MiratoExtension(FavaExtensionBase):
    """Mirato 插件主类 - 模板市场平台"""

    report_title = "Mirato"

    @property
    def name(self) -> str:
        """返回扩展名称，用于模板查找"""
        return "mirato"

    def __init__(self, *args, **kwargs):
        # 调用父类初始化（设置 self.ledger, self.config 等）
        super().__init__(*args, **kwargs)

        # 初始化属性（核心组件会在 after_load_file 中初始化）
        self.template_registry: Optional[TemplateRegistry] = None
        self.template_loader: Optional[TemplateLoader] = None
        self.dependency_manager: Optional[DependencyManager] = None
        self.market_engine: Optional[MarketTemplateEngine] = None
        self.template_context: Optional[TemplateContext] = None

        # 缓存
        self._setup_done = False

    def _ensure_template_loader(self, template_dir: Path) -> None:
        """确保插件模板目录被 Flask/Jinja 加载"""
        filesystem_loader = FileSystemLoader(str(template_dir))
        loader = getattr(current_app, "jinja_loader", None)

        if loader is None:
            current_app.jinja_loader = filesystem_loader
            return

        if isinstance(loader, ChoiceLoader):
            for child in loader.loaders:
                if (
                    isinstance(child, FileSystemLoader)
                    and str(template_dir) in getattr(child, "searchpath", [])
                ):
                    return
            current_app.jinja_loader = ChoiceLoader(
                [filesystem_loader, *loader.loaders]
            )
            return

        if isinstance(loader, FileSystemLoader):
            search_paths = getattr(loader, "searchpath", [])
            if str(template_dir) not in search_paths:
                search_paths.append(str(template_dir))
            return

        current_app.jinja_loader = ChoiceLoader([loader, filesystem_loader])

    def _get_config(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        # 从 Fava 配置中读取
        config = getattr(current_app, "config", {})
        mirato_config = config.get("FAVA_MIRATO_CONFIG", {})
        return mirato_config.get(key, default)

    def _initialize_components(self):
        """初始化核心组件（在 after_load_file 中调用，需要 Flask 应用上下文）"""
        try:
            logger.info("Initializing Fava Mirato core components...")

            # 获取配置
            template_repos = self._get_config("template_repos", [])
            package_dir = Path(__file__).parent.parent / "data" / "templates"

            # 初始化核心组件
            self.template_registry = TemplateRegistry(
                package_dir=package_dir, remote_repos=template_repos
            )
            self.template_loader = TemplateLoader()
            self.dependency_manager = DependencyManager()
            self.template_context = TemplateContext(self.ledger)

            # 扫描本地模板
            logger.info("Scanning local templates...")
            self.template_registry.scan_local()

            # 同步远程模板（如果配置了）
            if template_repos:
                logger.info(f"Syncing remote templates from {len(template_repos)} repos...")
                self.template_registry.sync_remote()

            # 初始化旧的模板引擎（向后兼容）
            template_root = Path(__file__).parent.parent / "templates"
            marketplace_dir = Path(__file__).parent.parent / "data" / "templates"
            self.market_engine = MarketTemplateEngine(marketplace_dir)
            self._ensure_template_loader(template_root)

            logger.info("Fava Mirato core components initialized!")
        except Exception as e:
            logger.error(f"Failed to initialize Fava Mirato: {e}")
            import traceback
            traceback.print_exc()

    def after_load_file(self):
        """Fava 生命周期钩子：在账本文件加载后调用"""
        if self._setup_done:
            return

        try:
            # 初始化核心组件（需要在有 Flask 应用上下文时）
            if self.template_registry is None:
                self._initialize_components()

            self._setup_done = True
            logger.info("Fava Mirato initialized successfully!")
        except Exception as e:
            logger.error(f"Failed to initialize Fava Mirato: {e}")
            import traceback
            traceback.print_exc()

    # 向后兼容方法

    def get_accounts(self) -> List[Dict[str, Any]]:
        """获取所有账户信息（向后兼容）"""
        return self.template_context.get_accounts()

    def get_commodities(self) -> List[str]:
        """获取所有商品/货币（向后兼容）"""
        return self.template_context.get_commodities()

    def execute_bql(self, bql_query: str) -> Dict[str, Any]:
        """执行 BQL 查询（向后兼容）"""
        return self.template_context.execute_bql(bql_query)

    def get_template_variables(self) -> Dict[str, Any]:
        """获取模板变量（向后兼容）"""
        return {
            "accounts": self.get_accounts(),
            "commodities": self.get_commodities(),
            "account_names": [acc["name"] for acc in self.get_accounts()],
        }
