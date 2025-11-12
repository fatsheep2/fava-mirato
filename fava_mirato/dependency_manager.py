"""依赖管理器 - 检查和管理模板依赖"""

from __future__ import annotations

import logging
import importlib.util
import subprocess
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum

import requests

logger = logging.getLogger(__name__)


class DependencyType(Enum):
    """依赖类型"""

    PYTHON_PACKAGE = "python_package"
    EXTERNAL_SERVICE = "external_service"
    BEANCOUNT_PLUGIN = "beancount_plugin"
    FAVA_EXTENSION = "fava_extension"


@dataclass
class DependencyStatus:
    """依赖状态"""

    name: str
    type: DependencyType
    required: bool
    available: bool
    version: Optional[str] = None
    error: Optional[str] = None
    install_command: Optional[str] = None
    install_guide: Optional[str] = None


@dataclass
class DependencyCheckResult:
    """依赖检查结果"""

    all_satisfied: bool = True
    missing: List[DependencyStatus] = field(default_factory=list)
    optional_missing: List[DependencyStatus] = field(default_factory=list)
    satisfied: List[DependencyStatus] = field(default_factory=list)

    def add_missing(
        self, dep_type: str, name: str, required: bool = True, **kwargs
    ) -> None:
        """添加缺失的依赖"""
        status = DependencyStatus(
            name=name,
            type=DependencyType(dep_type),
            required=required,
            available=False,
            **kwargs,
        )

        if required:
            self.missing.append(status)
            self.all_satisfied = False
        else:
            self.optional_missing.append(status)

    def add_satisfied(self, dep_type: str, name: str, **kwargs) -> None:
        """添加已满足的依赖"""
        status = DependencyStatus(
            name=name,
            type=DependencyType(dep_type),
            required=True,
            available=True,
            **kwargs,
        )
        self.satisfied.append(status)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "all_satisfied": self.all_satisfied,
            "missing": [
                {
                    "name": dep.name,
                    "type": dep.type.value,
                    "required": dep.required,
                    "error": dep.error,
                    "install_command": dep.install_command,
                    "install_guide": dep.install_guide,
                }
                for dep in self.missing
            ],
            "optional_missing": [
                {
                    "name": dep.name,
                    "type": dep.type.value,
                    "error": dep.error,
                    "install_command": dep.install_command,
                }
                for dep in self.optional_missing
            ],
            "satisfied": [
                {"name": dep.name, "type": dep.type.value, "version": dep.version}
                for dep in self.satisfied
            ],
        }


class DependencyManager:
    """依赖管理器"""

    def __init__(self):
        """初始化依赖管理器"""
        self._package_cache: Dict[str, Optional[str]] = {}
        self._service_cache: Dict[str, bool] = {}

    def check(self, template_metadata: Any) -> DependencyCheckResult:
        """
        检查模板的所有依赖

        Args:
            template_metadata: 模板元数据（TemplateMetadata 对象）

        Returns:
            依赖检查结果
        """
        result = DependencyCheckResult()

        dependencies = template_metadata.dependencies
        if not dependencies:
            return result

        # 检查 Python 包依赖
        for pkg_spec in dependencies.get("python_packages", []):
            self._check_python_package(pkg_spec, result)

        # 检查外部服务依赖
        for service in dependencies.get("external_services", []):
            self._check_external_service(service, result)

        # 检查 Beancount 插件依赖
        for plugin in dependencies.get("beancount_plugins", []):
            self._check_beancount_plugin(plugin, result)

        # 检查 Fava 扩展依赖
        for extension in dependencies.get("fava_extensions", []):
            self._check_fava_extension(extension, result)

        return result

    def _check_python_package(
        self, pkg_spec: str, result: DependencyCheckResult
    ) -> None:
        """
        检查 Python 包依赖

        Args:
            pkg_spec: 包规格，如 "ollama>=0.1.0" 或 "pandas"
        """
        # 解析包名和版本要求
        if ">=" in pkg_spec:
            pkg_name, required_version = pkg_spec.split(">=")
            pkg_name = pkg_name.strip()
            required_version = required_version.strip()
        elif "==" in pkg_spec:
            pkg_name, required_version = pkg_spec.split("==")
            pkg_name = pkg_name.strip()
            required_version = required_version.strip()
        else:
            pkg_name = pkg_spec.strip()
            required_version = None

        # 检查缓存
        if pkg_name in self._package_cache:
            installed_version = self._package_cache[pkg_name]
            if installed_version:
                result.add_satisfied(
                    "python_package", pkg_name, version=installed_version
                )
                return

        # 检查包是否已安装
        installed_version = self._get_package_version(pkg_name)

        if installed_version:
            # 检查版本是否满足要求
            if required_version and not self._check_version(
                installed_version, required_version
            ):
                result.add_missing(
                    "python_package",
                    pkg_name,
                    required=True,
                    error=f"Version {installed_version} installed, but {required_version}+ required",
                    install_command=f"pip install --upgrade {pkg_spec}",
                )
            else:
                result.add_satisfied(
                    "python_package", pkg_name, version=installed_version
                )
                self._package_cache[pkg_name] = installed_version
        else:
            result.add_missing(
                "python_package",
                pkg_name,
                required=True,
                error=f"Package not installed",
                install_command=f"pip install {pkg_spec}",
            )
            self._package_cache[pkg_name] = None

    def _get_package_version(self, pkg_name: str) -> Optional[str]:
        """获取已安装包的版本"""
        try:
            # 尝试导入包
            spec = importlib.util.find_spec(pkg_name)
            if spec is None:
                return None

            # 尝试获取版本
            module = importlib.import_module(pkg_name)
            version = getattr(module, "__version__", None)

            if version:
                return version

            # 尝试从 metadata 获取版本
            try:
                from importlib.metadata import version as get_version

                return get_version(pkg_name)
            except Exception:
                # 包存在但无法获取版本
                return "unknown"

        except Exception:
            return None

    def _check_version(self, installed: str, required: str) -> bool:
        """检查版本是否满足要求"""
        if installed == "unknown":
            return True  # 无法确定版本，假设满足

        try:
            installed_parts = [int(x) for x in installed.split(".")]
            required_parts = [int(x) for x in required.split(".")]

            # 补齐长度
            max_len = max(len(installed_parts), len(required_parts))
            installed_parts.extend([0] * (max_len - len(installed_parts)))
            required_parts.extend([0] * (max_len - len(required_parts)))

            for i_part, r_part in zip(installed_parts, required_parts):
                if i_part > r_part:
                    return True
                elif i_part < r_part:
                    return False

            return True  # 相等
        except Exception:
            # 解析失败，使用字符串比较
            return installed >= required

    def _check_external_service(
        self, service: Dict[str, Any], result: DependencyCheckResult
    ) -> None:
        """
        检查外部服务依赖

        Args:
            service: 服务配置字典，例如:
                {
                    "name": "Ollama",
                    "type": "ollama",
                    "required": true,
                    "check_url": "http://localhost:11434/api/tags",
                    "install_guide": "https://ollama.com/download"
                }
        """
        service_name = service.get("name", "Unknown Service")
        service_type = service.get("type", "unknown")
        required = service.get("required", True)
        check_url = service.get("check_url")
        install_guide = service.get("install_guide")

        # 检查缓存
        cache_key = f"{service_type}:{check_url}"
        if cache_key in self._service_cache:
            if self._service_cache[cache_key]:
                result.add_satisfied("external_service", service_name)
                return

        # 检查服务是否可用
        available = self._is_service_available(check_url)

        if available:
            result.add_satisfied("external_service", service_name)
            self._service_cache[cache_key] = True
        else:
            if required:
                result.add_missing(
                    "external_service",
                    service_name,
                    required=True,
                    error=f"Service not available at {check_url}",
                    install_guide=install_guide,
                )
            else:
                result.add_missing(
                    "external_service",
                    service_name,
                    required=False,
                    error=f"Service not available at {check_url}",
                    install_guide=install_guide,
                )
            self._service_cache[cache_key] = False

    def _is_service_available(self, check_url: Optional[str]) -> bool:
        """检查外部服务是否可用"""
        if not check_url:
            return False

        try:
            response = requests.get(check_url, timeout=3)
            return response.status_code == 200
        except Exception as e:
            logger.debug(f"Service check failed for {check_url}: {e}")
            return False

    def _check_beancount_plugin(
        self, plugin: str, result: DependencyCheckResult
    ) -> None:
        """
        检查 Beancount 插件依赖

        Args:
            plugin: 插件名称或模块路径
        """
        # 尝试导入插件
        try:
            importlib.import_module(plugin)
            result.add_satisfied("beancount_plugin", plugin)
        except ImportError:
            result.add_missing(
                "beancount_plugin",
                plugin,
                required=True,
                error=f"Plugin not found: {plugin}",
                install_command=f"pip install {plugin}",
            )

    def _check_fava_extension(
        self, extension: str, result: DependencyCheckResult
    ) -> None:
        """
        检查 Fava 扩展依赖

        Args:
            extension: 扩展名称或模块路径
        """
        # 尝试导入扩展
        try:
            importlib.import_module(extension)
            result.add_satisfied("fava_extension", extension)
        except ImportError:
            result.add_missing(
                "fava_extension",
                extension,
                required=True,
                error=f"Extension not found: {extension}",
                install_command=f"pip install {extension}",
            )

    def install_python_packages(self, packages: List[str]) -> Dict[str, bool]:
        """
        安装 Python 包

        Args:
            packages: 包规格列表

        Returns:
            安装结果 {package: success}
        """
        results = {}

        for pkg_spec in packages:
            try:
                logger.info(f"Installing Python package: {pkg_spec}")
                subprocess.run(
                    ["pip", "install", pkg_spec],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                results[pkg_spec] = True

                # 清除缓存
                pkg_name = pkg_spec.split(">=")[0].split("==")[0].strip()
                if pkg_name in self._package_cache:
                    del self._package_cache[pkg_name]

            except subprocess.CalledProcessError as e:
                logger.error(f"Failed to install {pkg_spec}: {e.stderr}")
                results[pkg_spec] = False

        return results

    def clear_cache(self) -> None:
        """清除依赖检查缓存"""
        self._package_cache.clear()
        self._service_cache.clear()

    def get_missing_dependencies_message(
        self, result: DependencyCheckResult
    ) -> str:
        """
        生成缺失依赖的用户友好消息

        Args:
            result: 依赖检查结果

        Returns:
            格式化的错误消息
        """
        if result.all_satisfied:
            return ""

        lines = ["This template has missing dependencies:\n"]

        for dep in result.missing:
            lines.append(f"\n❌ {dep.name} ({dep.type.value})")
            if dep.error:
                lines.append(f"   Error: {dep.error}")
            if dep.install_command:
                lines.append(f"   Install: {dep.install_command}")
            if dep.install_guide:
                lines.append(f"   Guide: {dep.install_guide}")

        if result.optional_missing:
            lines.append("\n\nOptional dependencies (not required):")
            for dep in result.optional_missing:
                lines.append(f"\n⚠️  {dep.name} ({dep.type.value})")
                if dep.install_command:
                    lines.append(f"   Install: {dep.install_command}")

        return "\n".join(lines)
