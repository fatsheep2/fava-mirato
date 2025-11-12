"""配置管理器 - 管理项目配置文件"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)


class ConfigManager:
    """配置管理器"""

    def __init__(self, project_dir: Optional[Path] = None):
        """
        初始化配置管理器

        Args:
            project_dir: 项目目录（beancount 文件所在目录），如果为 None 则使用当前工作目录
        """
        if project_dir:
            self.project_dir = Path(project_dir)
        else:
            self.project_dir = Path.cwd()
        
        self.config_dir = self.project_dir / ".fava-mirato"
        self.config_file = self.config_dir / "config.json"
        
        # 确保配置目录存在
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # 加载配置
        self._config: Dict[str, Any] = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        if not self.config_file.exists():
            return self._get_default_config()

        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                config = json.load(f)
            # 合并默认配置，确保所有字段都存在
            default = self._get_default_config()
            default.update(config)
            return default
        except Exception as e:
            logger.error(f"Failed to load config file {self.config_file}: {e}")
            return self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "quick_access_order": [],
            "installed_templates": [],
            "template_dependencies": {},  # {template_id: [package1, package2, ...]}
            "dependency_usage": {},  # {package: [template_id1, template_id2, ...]}
            "settings": {
                "language": "zh_CN",
                "auto_install_dependencies": True,
                "auto_remove_dependencies": False,  # 是否自动卸载未使用的依赖
            },
            "template_customizations": {},
        }

    def _save_config(self) -> bool:
        """保存配置到文件"""
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            logger.error(f"Failed to save config file {self.config_file}: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键，支持点号分隔的路径，如 'settings.language'
            default: 默认值

        Returns:
            配置值
        """
        value = self._config
        for part in key.split("."):
            if isinstance(value, dict):
                value = value.get(part)
            else:
                return default
        
        return value if value is not None else default

    def set(self, key: str, value: Any) -> bool:
        """
        设置配置值

        Args:
            key: 配置键，支持点号分隔的路径
            value: 配置值

        Returns:
            是否保存成功
        """
        parts = key.split(".")
        config = self._config
        
        # 导航到目标位置
        for part in parts[:-1]:
            if part not in config:
                config[part] = {}
            config = config[part]
        
        # 设置值
        config[parts[-1]] = value
        
        return self._save_config()

    def get_quick_access_order(self) -> List[str]:
        """获取快捷访问排序"""
        return self.get("quick_access_order", [])

    def set_quick_access_order(self, order: List[str]) -> bool:
        """
        设置快捷访问排序

        Args:
            order: 模板 ID 列表，按顺序排列

        Returns:
            是否保存成功
        """
        self._config["quick_access_order"] = order
        return self._save_config()

    def get_installed_templates(self) -> List[str]:
        """获取已安装模板列表"""
        return self.get("installed_templates", [])

    def add_installed_template(self, template_id: str) -> bool:
        """
        添加已安装模板

        Args:
            template_id: 模板 ID

        Returns:
            是否保存成功
        """
        installed = self.get_installed_templates()
        if template_id not in installed:
            installed.append(template_id)
            self._config["installed_templates"] = installed
            return self._save_config()
        return True

    def remove_installed_template(self, template_id: str) -> bool:
        """
        移除已安装模板

        Args:
            template_id: 模板 ID

        Returns:
            是否保存成功
        """
        installed = self.get_installed_templates()
        if template_id in installed:
            installed.remove(template_id)
            self._config["installed_templates"] = installed
            return self._save_config()
        return True

    def get_settings(self) -> Dict[str, Any]:
        """获取设置"""
        return self.get("settings", {})

    def get_setting(self, key: str, default: Any = None) -> Any:
        """
        获取设置值

        Args:
            key: 设置键
            default: 默认值

        Returns:
            设置值
        """
        settings = self.get_settings()
        return settings.get(key, default)

    def set_setting(self, key: str, value: Any) -> bool:
        """
        设置设置值

        Args:
            key: 设置键
            value: 设置值

        Returns:
            是否保存成功
        """
        if "settings" not in self._config:
            self._config["settings"] = {}
        self._config["settings"][key] = value
        return self._save_config()
    
    def save(self) -> bool:
        """保存配置（别名方法）"""
        return self._save_config()

    def export_config(self) -> Dict[str, Any]:
        """
        导出配置（用于分享）

        Returns:
            配置字典
        """
        return {
            "quick_access_order": self.get_quick_access_order(),
            "installed_templates": self.get_installed_templates(),
            "settings": self.get_settings(),
        }

    def import_config(self, config: Dict[str, Any]) -> bool:
        """
        导入配置（从分享的配置恢复）

        Args:
            config: 配置字典

        Returns:
            是否导入成功
        """
        if "quick_access_order" in config:
            self._config["quick_access_order"] = config["quick_access_order"]
        if "installed_templates" in config:
            self._config["installed_templates"] = config["installed_templates"]
        if "settings" in config:
            self._config["settings"] = config["settings"]
        
        return self._save_config()

    def get_all(self) -> Dict[str, Any]:
        """获取所有配置"""
        return self._config.copy()
    
    def add_template_dependency(self, template_id: str, package: str) -> bool:
        """
        记录模板安装的依赖
        
        Args:
            template_id: 模板 ID
            package: 包名称
            
        Returns:
            是否保存成功
        """
        if "template_dependencies" not in self._config:
            self._config["template_dependencies"] = {}
        if "dependency_usage" not in self._config:
            self._config["dependency_usage"] = {}
        
        # 记录模板的依赖
        if template_id not in self._config["template_dependencies"]:
            self._config["template_dependencies"][template_id] = []
        if package not in self._config["template_dependencies"][template_id]:
            self._config["template_dependencies"][template_id].append(package)
        
        # 记录依赖的使用情况
        if package not in self._config["dependency_usage"]:
            self._config["dependency_usage"][package] = []
        if template_id not in self._config["dependency_usage"][package]:
            self._config["dependency_usage"][package].append(template_id)
        
        return self._save_config()
    
    def remove_template_dependency(self, template_id: str, package: str) -> bool:
        """
        移除模板的依赖记录
        
        Args:
            template_id: 模板 ID
            package: 包名称
            
        Returns:
            是否保存成功
        """
        if "template_dependencies" not in self._config:
            return True
        
        # 从模板依赖列表中移除
        if template_id in self._config["template_dependencies"]:
            if package in self._config["template_dependencies"][template_id]:
                self._config["template_dependencies"][template_id].remove(package)
            if not self._config["template_dependencies"][template_id]:
                del self._config["template_dependencies"][template_id]
        
        # 从依赖使用情况中移除
        if "dependency_usage" in self._config:
            if package in self._config["dependency_usage"]:
                if template_id in self._config["dependency_usage"][package]:
                    self._config["dependency_usage"][package].remove(template_id)
                if not self._config["dependency_usage"][package]:
                    del self._config["dependency_usage"][package]
        
        return self._save_config()
    
    def get_template_dependencies(self, template_id: str) -> List[str]:
        """
        获取模板的依赖列表
        
        Args:
            template_id: 模板 ID
            
        Returns:
            依赖包列表
        """
        if "template_dependencies" not in self._config:
            return []
        return self._config["template_dependencies"].get(template_id, [])
    
    def get_dependency_usage(self, package: str) -> List[str]:
        """
        获取依赖的使用情况（哪些模板在使用）
        
        Args:
            package: 包名称
            
        Returns:
            使用该包的模板 ID 列表
        """
        if "dependency_usage" not in self._config:
            return []
        return self._config["dependency_usage"].get(package, [])
    
    def get_unused_dependencies(self, template_id: str) -> List[str]:
        """
        获取模板卸载后不再使用的依赖
        
        Args:
            template_id: 模板 ID
            
        Returns:
            不再使用的依赖包列表
        """
        template_deps = self.get_template_dependencies(template_id)
        unused = []
        
        for package in template_deps:
            usage = self.get_dependency_usage(package)
            # 如果只有当前模板使用，或者没有其他模板使用
            if len(usage) <= 1 and template_id in usage:
                unused.append(package)
        
        return unused

