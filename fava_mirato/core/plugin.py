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
from fava_mirato.core.i18n import I18nManager
from fava_mirato.core.config import ConfigManager
from fava_mirato.core.routes import register_routes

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
        self.i18n: Optional[I18nManager] = None
        self.config: Optional[ConfigManager] = None

        # 缓存
        self._setup_done = False
        
        # 尝试在初始化时注册路由（如果应用上下文可用）
        try:
            from flask import has_app_context, current_app
            if has_app_context():
                try:
                    register_routes(self)
                except Exception as e:
                    logger.debug(f"Could not register routes in __init__ (will try later): {e}")
        except Exception:
            pass  # 如果无法导入或检查，稍后再试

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

            # 获取项目目录（beancount 文件所在目录）
            project_dir = None
            if hasattr(self.ledger, 'beancount_file') and self.ledger.beancount_file:
                project_dir = Path(self.ledger.beancount_file).parent
            elif hasattr(self.ledger, 'source_path') and self.ledger.source_path:
                project_dir = Path(self.ledger.source_path).parent
            else:
                # 尝试从 Fava 配置获取
                try:
                    from flask import current_app
                    if hasattr(current_app, 'config'):
                        beancount_file = current_app.config.get('BEANCOUNT_FILE')
                        if beancount_file:
                            project_dir = Path(beancount_file).parent
                except Exception:
                    pass

            # 初始化配置管理器
            self.config = ConfigManager(project_dir=project_dir)
            
            # 初始化 i18n 管理器
            # 从 Fava 获取语言设置（优先）
            language = "zh_CN"  # 默认值
            try:
                from flask import current_app
                if hasattr(current_app, 'config'):
                    # 尝试多种方式获取语言
                    fava_language = (
                        current_app.config.get('LANGUAGE') or
                        current_app.config.get('language') or
                        getattr(current_app, 'language', None)
                    )
                    if fava_language:
                        language = fava_language
                    # 尝试从 ledger 获取
                    elif hasattr(self.ledger, 'options') and hasattr(self.ledger.options, 'language'):
                        language = self.ledger.options.language
                    # 尝试从 Fava 的全局配置获取
                    elif hasattr(current_app, 'jinja_env') and hasattr(current_app.jinja_env, 'globals'):
                        if 'language' in current_app.jinja_env.globals:
                            language = current_app.jinja_env.globals['language']
            except Exception as e:
                logger.debug(f"Failed to get language from Fava: {e}")
            
            # 如果还是默认值，尝试从 config 获取
            if language == "zh_CN":
                language = self._get_config("language") or self.config.get_setting("language", "zh_CN")
            
            # 标准化语言代码（zh_CN -> zh_CN, zh -> zh_CN）
            if language.startswith('zh'):
                language = 'zh_CN'
            elif language.startswith('en'):
                language = 'en_US'
            
            self.i18n = I18nManager(default_language=language)
            self.i18n.set_language(language)
            logger.info(f"Initialized i18n with language: {language}")

            # 初始化核心组件
            self.template_registry = TemplateRegistry(
                package_dir=package_dir, 
                remote_repos=template_repos,
                project_dir=project_dir,
                config=self.config  # 传递配置管理器用于依赖跟踪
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

            # 注册 API 路由（需要在 Flask 应用上下文中）
            try:
                register_routes(self)
            except Exception as e:
                logger.error(f"Failed to register API routes: {e}", exc_info=True)
                # 不抛出异常，让其他功能继续工作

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

            # 确保路由已注册（在 after_load_file 中再次尝试注册）
            try:
                from fava_mirato.core.routes import register_routes
                register_routes(self)
            except Exception as e:
                logger.warning(f"Route registration in after_load_file failed (may already be registered): {e}")

            # 注册所有已加载模板的路由
            self._register_template_routes()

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

    def _register_template_routes(self):
        """注册所有已加载模板的路由"""
        if not self.template_registry or not self.template_loader:
            return
        
        try:
            from flask import current_app
            from fava_mirato.core.routes import _register_template_route, _add_template_route_to_delayed_registry
            
            # 获取所有模板，包括本地模板（它们默认是"已安装"的）
            all_templates = self.template_registry.list_all()
            
            # 过滤出已安装的模板或本地模板（source为"local"或"installed"）
            # 注意：本地扫描的模板source是"installed"，但installed字段可能是False
            templates_to_register = [
                t for t in all_templates 
                if t.installed or t.source in ("local", "installed") or t.id == "ai-assistant"
            ]
            
            registered_count = 0
            for metadata in templates_to_register:
                template_id = metadata.id
                
                loaded = self.template_loader.load(template_id, metadata)
                if not loaded or not loaded.handler:
                    continue
                
                # 获取handler注册的路由
                routes = loaded.handler.get_routes()
                for route_info in routes:
                    full_path = f'/mirato/api/templates/{template_id}/{route_info["path"].lstrip("/")}'
                    
                    # 尝试直接注册
                    try:
                        _register_template_route(
                            current_app,
                            full_path,
                            route_info["handler"],
                            route_info["methods"],
                            template_id,
                            self
                        )
                        registered_count += 1
                    except (AssertionError, RuntimeError) as e:
                        # 如果无法直接注册（Flask 2.2+限制），使用延迟注册
                        logger.warning(f"Cannot register route {full_path} directly, using delayed registration: {e}")
                        _add_template_route_to_delayed_registry(
                            current_app,
                            full_path,
                            route_info["handler"],
                            route_info["methods"],
                            template_id,
                            self
                        )
                        registered_count += 1
                    
            logger.info(f"Registered {registered_count} routes for {len(templates_to_register)} templates")
        except Exception as e:
            logger.error(f"Failed to register template routes: {e}", exc_info=True)
