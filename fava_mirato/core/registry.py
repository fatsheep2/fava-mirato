"""模板注册中心 - 管理模板发现、安装和更新"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

import requests

logger = logging.getLogger(__name__)


@dataclass
class TemplateMetadata:
    """模板元数据"""

    id: str
    version: str
    name: str
    name_i18n: Dict[str, str] = field(default_factory=dict)
    description: str = ""
    description_i18n: Dict[str, str] = field(default_factory=dict)
    author: Optional[str] = None
    license: str = "MIT"
    category: str = "report"  # report, dashboard, analysis, tool
    tags: List[str] = field(default_factory=list)
    dependencies: Dict[str, Any] = field(default_factory=dict)
    capabilities: Dict[str, bool] = field(default_factory=dict)
    homepage: Optional[str] = None
    screenshots: List[str] = field(default_factory=list)
    i18n: Dict[str, Dict[str, str]] = field(default_factory=dict)  # 模板内容的多语言配置

    # 运行时信息
    source: str = "local"  # local, remote, installed
    installed: bool = False
    installed_version: Optional[str] = None
    repo_url: Optional[str] = None
    local_path: Optional[Path] = None
    install_date: Optional[datetime] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> TemplateMetadata:
        """从字典创建元数据"""
        # 支持 title 和 name 字段（向后兼容）
        name = data.get("name") or data.get("title", data["id"])
        return cls(
            id=data["id"],
            version=data.get("version", "1.0.0"),
            name=name,
            name_i18n=data.get("name_i18n", {}),
            description=data.get("description", ""),
            description_i18n=data.get("description_i18n", {}),
            author=data.get("author"),
            license=data.get("license", "MIT"),
            category=data.get("category", "report"),
            tags=data.get("tags", []),
            dependencies=data.get("dependencies", {}),
            capabilities=data.get("capabilities", {}),
            homepage=data.get("homepage"),
            screenshots=data.get("screenshots", []),
            i18n=data.get("i18n", {}),
        )

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "version": self.version,
            "name": self.name,
            "name_i18n": self.name_i18n,
            "description": self.description,
            "description_i18n": self.description_i18n,
            "author": self.author,
            "license": self.license,
            "category": self.category,
            "tags": self.tags,
            "dependencies": self.dependencies,
            "capabilities": self.capabilities,
            "homepage": self.homepage,
            "screenshots": self.screenshots,
            "i18n": self.i18n,
            "source": self.source,
            "installed": self.installed,
            "installed_version": self.installed_version,
            "repo_url": self.repo_url,
            "install_date": self.install_date.isoformat() if self.install_date else None,
        }
    
    def get_localized_name(self, language: str) -> str:
        """获取本地化的名称"""
        # 标准化语言代码
        if language.startswith('zh'):
            language = 'zh_CN'
        elif language.startswith('en'):
            language = 'en_US'
        
        # 如果指定语言有翻译，返回翻译
        if language in self.name_i18n:
            return self.name_i18n[language]
        
        # 如果没有翻译，返回默认名称（通常是中文的 title）
        return self.name
    
    def get_localized_description(self, language: str) -> str:
        """获取本地化的描述"""
        # 标准化语言代码
        if language.startswith('zh'):
            language = 'zh_CN'
        elif language.startswith('en'):
            language = 'en_US'
        
        # 如果指定语言有翻译，返回翻译
        if language in self.description_i18n:
            return self.description_i18n[language]
        
        # 如果没有翻译，返回默认描述（通常是中文的 description）
        return self.description


class TemplateRegistry:
    """模板注册中心"""

    def __init__(
        self,
        local_dir: Optional[Path] = None,
        package_dir: Optional[Path] = None,
        remote_repos: Optional[List[str]] = None,
        project_dir: Optional[Path] = None,
        config: Optional[Any] = None,
    ):
        """
        初始化模板注册中心

        Args:
            local_dir: 用户本地模板目录（如果提供则使用，否则使用项目目录下的 .fava-mirato/templates）
            package_dir: 插件内置模板目录 (fava_mirato/data/templates)
            remote_repos: 远程模板仓库列表
            project_dir: 项目目录（beancount 文件所在目录），如果提供则在此目录下创建 .fava-mirato
            config: ConfigManager 实例（用于依赖跟踪）
        """
        self.config = config  # 配置管理器，用于依赖跟踪
        # 确定项目目录
        if project_dir:
            self.project_dir = Path(project_dir)
        else:
            # 默认使用当前工作目录（如果无法获取账本文件目录）
            self.project_dir = Path.cwd()
        
        # 用户本地模板目录（项目目录下的 .fava-mirato/templates）
        if local_dir:
            self.local_dir = Path(local_dir)
        else:
            self.local_dir = self.project_dir / ".fava-mirato" / "templates"
        self.local_dir.mkdir(parents=True, exist_ok=True)

        # 插件内置模板目录
        self.package_dir = package_dir or (
            Path(__file__).parent.parent / "data" / "templates"
        )

        # 远程仓库列表
        self.remote_repos = remote_repos or []

        # 模板索引 {template_id: TemplateMetadata}
        self.templates: Dict[str, TemplateMetadata] = {}

        # 安装记录文件（项目目录下的 .fava-mirato/installed.json）
        self.install_db_path = self.project_dir / ".fava-mirato" / "installed.json"
        self.install_db_path.parent.mkdir(parents=True, exist_ok=True)

        # 加载安装记录
        self._load_install_db()

    def _load_install_db(self) -> None:
        """加载安装记录"""
        if not self.install_db_path.exists():
            return

        try:
            with open(self.install_db_path, "r", encoding="utf-8") as f:
                db = json.load(f)

            for template_id, info in db.items():
                if template_id in self.templates:
                    self.templates[template_id].installed = True
                    self.templates[template_id].installed_version = info.get("version")
                    if info.get("install_date"):
                        self.templates[template_id].install_date = datetime.fromisoformat(
                            info["install_date"]
                        )
        except Exception as e:
            logger.error(f"Failed to load install database: {e}")

    def _save_install_db(self) -> None:
        """保存安装记录"""
        db = {}
        for template_id, meta in self.templates.items():
            if meta.installed:
                db[template_id] = {
                    "version": meta.installed_version or meta.version,
                    "install_date": (
                        meta.install_date.isoformat() if meta.install_date else None
                    ),
                    "repo_url": meta.repo_url,
                }

        try:
            self.install_db_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.install_db_path, "w", encoding="utf-8") as f:
                json.dump(db, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to save install database: {e}")

    def scan_local(self) -> List[TemplateMetadata]:
        """扫描本地模板（插件内置 + 用户安装）"""
        found_templates = []

        # 1. 扫描插件内置模板
        if self.package_dir.exists():
            found_templates.extend(self._scan_directory(self.package_dir, source="builtin"))

        # 2. 扫描用户安装的模板
        if self.local_dir.exists():
            found_templates.extend(self._scan_directory(self.local_dir, source="installed"))

        return found_templates

    def _scan_directory(self, directory: Path, source: str = "local") -> List[TemplateMetadata]:
        """扫描目录中的模板"""
        found_templates = []

        # 扫描 JSON 格式的模板（简单模板，不需要 manifest）
        for json_file in directory.glob("*.json"):
            try:
                with open(json_file, "r", encoding="utf-8") as f:
                    data = json.load(f)

                # 简单模板格式（只有 template.json，没有单独的 manifest）
                if "id" in data:
                    meta = TemplateMetadata.from_dict(data)
                    meta.source = source
                    # 内置模板默认未安装，需要用户手动安装；只有用户安装的模板才标记为已安装
                    meta.installed = (source == "installed")
                    meta.local_path = json_file
                    found_templates.append(meta)
                    self.templates[meta.id] = meta
            except Exception as e:
                logger.warning(f"Failed to load template {json_file}: {e}")

        # 扫描目录格式的模板（有 manifest.json 或 template.json）
        for template_dir in directory.iterdir():
            if not template_dir.is_dir():
                continue

            # 尝试 manifest.json 或 template.json
            manifest_path = template_dir / "manifest.json"
            if not manifest_path.exists():
                manifest_path = template_dir / "template.json"
            
            if not manifest_path.exists():
                continue

            try:
                with open(manifest_path, "r", encoding="utf-8") as f:
                    manifest_data = json.load(f)

                meta = TemplateMetadata.from_dict(manifest_data)
                meta.source = source
                # 内置模板默认未安装，需要用户手动安装；只有用户安装的模板才标记为已安装
                meta.installed = (source == "installed")
                meta.local_path = template_dir

                found_templates.append(meta)
                self.templates[meta.id] = meta
            except Exception as e:
                logger.warning(f"Failed to load template from {template_dir}: {e}")

        return found_templates

    def sync_remote(self, repo_url: Optional[str] = None) -> List[TemplateMetadata]:
        """
        从远程仓库同步模板索引

        Args:
            repo_url: 仓库 URL，如果为 None 则同步所有配置的仓库

        Returns:
            新发现的模板列表
        """
        repos_to_sync = [repo_url] if repo_url else self.remote_repos
        found_templates = []

        for repo in repos_to_sync:
            try:
                templates = self._fetch_remote_registry(repo)
                found_templates.extend(templates)
            except Exception as e:
                logger.error(f"Failed to sync remote repo {repo}: {e}")

        return found_templates

    def _fetch_remote_registry(self, repo_url: str) -> List[TemplateMetadata]:
        """从远程仓库获取模板索引"""
        # 构建 registry.json 的 URL
        if "github.com" in repo_url:
            # 转换为 raw.githubusercontent.com URL
            parts = repo_url.replace("https://github.com/", "").split("/")
            if len(parts) >= 2:
                owner, repo = parts[0], parts[1]
                registry_url = (
                    f"https://raw.githubusercontent.com/{owner}/{repo}/main/registry.json"
                )
            else:
                logger.error(f"Invalid GitHub URL: {repo_url}")
                return []
        else:
            # 假设是直接的 URL
            registry_url = f"{repo_url}/registry.json"

        try:
            response = requests.get(registry_url, timeout=10)
            response.raise_for_status()
            registry = response.json()

            templates = []
            for template_info in registry.get("templates", []):
                meta = TemplateMetadata.from_dict(template_info)
                meta.source = "remote"
                meta.repo_url = repo_url

                # 检查是否已安装
                if meta.id in self.templates and self.templates[meta.id].installed:
                    meta.installed = True
                    meta.installed_version = self.templates[meta.id].installed_version

                templates.append(meta)
                self.templates[meta.id] = meta

            logger.info(f"Synced {len(templates)} templates from {repo_url}")
            return templates

        except Exception as e:
            logger.error(f"Failed to fetch registry from {registry_url}: {e}")
            return []

    def install_template(self, template_id: str) -> bool:
        """
        安装模板

        Args:
            template_id: 模板 ID

        Returns:
            是否安装成功
        """
        meta = self.templates.get(template_id)
        if not meta:
            logger.error(f"Template {template_id} not found")
            return False

        if meta.source == "builtin":
            logger.info(f"Template {template_id} is built-in, no need to install")
            return True

        if meta.installed:
            logger.info(f"Template {template_id} is already installed")
            return True

        # 从远程下载
        if meta.source == "remote" and meta.repo_url:
            return self._download_template(meta)

        return False

    def _download_template(self, meta: TemplateMetadata) -> bool:
        """从远程仓库下载模板"""
        if not meta.repo_url:
            return False

        # 构建下载 URL
        if "github.com" in meta.repo_url:
            parts = meta.repo_url.replace("https://github.com/", "").split("/")
            if len(parts) >= 2:
                owner, repo = parts[0], parts[1]
                # 使用 GitHub API 下载整个模板目录
                api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/templates/{meta.id}"
            else:
                logger.error(f"Invalid GitHub URL: {meta.repo_url}")
                return False
        else:
            logger.error(f"Unsupported repo URL: {meta.repo_url}")
            return False

        try:
            # 创建本地目录
            template_dir = self.local_dir / meta.id
            template_dir.mkdir(parents=True, exist_ok=True)

            # 获取模板文件列表
            response = requests.get(api_url, timeout=10)
            response.raise_for_status()
            files = response.json()

            # 如果返回的是文件而不是目录
            if isinstance(files, dict) and files.get("type") == "file":
                files = [files]

            # 下载所有文件
            for file_info in files:
                if file_info["type"] == "file":
                    self._download_file(
                        file_info["download_url"], template_dir / file_info["name"]
                    )

            # 安装 Python 依赖
            requirements_file = template_dir / "requirements.txt"
            if requirements_file.exists():
                self._install_python_requirements(requirements_file)
            
            # 安装模板声明的依赖
            if meta.dependencies:
                installed_packages = self._install_template_dependencies(meta)
                # 记录依赖到配置中
                if hasattr(self, 'config') and self.config:
                    for pkg in installed_packages:
                        self.config.add_template_dependency(meta.id, pkg)

            # 更新元数据
            meta.installed = True
            meta.installed_version = meta.version
            meta.install_date = datetime.now()
            meta.local_path = template_dir

            # 保存安装记录
            self._save_install_db()

            logger.info(f"Successfully installed template {meta.id}")
            return True

        except Exception as e:
            logger.error(f"Failed to download template {meta.id}: {e}")
            # 清理失败的安装
            if template_dir.exists():
                shutil.rmtree(template_dir)
            return False

    def _download_file(self, url: str, dest: Path) -> None:
        """下载单个文件"""
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "wb") as f:
            f.write(response.content)

    def _install_python_requirements(self, requirements_file: Path) -> None:
        """安装 Python 依赖（从 requirements.txt）"""
        try:
            logger.info(f"Installing Python requirements from {requirements_file}")
            from .package_manager import PackageManagerDetector
            
            # 读取 requirements.txt
            with open(requirements_file, "r", encoding="utf-8") as f:
                packages = [line.strip() for line in f if line.strip() and not line.startswith("#")]
            
            # 使用智能包管理器安装
            for pkg in packages:
                success, message = PackageManagerDetector.install_package(
                    pkg, project_dir=self.project_dir
                )
                if not success:
                    logger.warning(f"Failed to install {pkg}: {message}")
        except Exception as e:
            logger.warning(f"Failed to install Python requirements: {e}")
    
    def _install_template_dependencies(self, meta: TemplateMetadata) -> List[str]:
        """
        安装模板声明的依赖
        
        Returns:
            成功安装的包名称列表（仅包名，不含版本号）
        """
        if not meta.dependencies:
            return []
        
        from .package_manager import PackageManagerDetector
        
        installed_packages = []
        
        # 处理 Python 包依赖
        python_packages = meta.dependencies.get("python_packages", [])
        if isinstance(python_packages, list):
            for pkg in python_packages:
                pkg_name = ""
                pkg_spec = ""
                
                if isinstance(pkg, dict):
                    # 新格式：{"name": "ollama", "version": ">=0.1.0"}
                    pkg_name = pkg.get("name", "")
                    pkg_version = pkg.get("version", "")
                    if pkg_version:
                        pkg_spec = f"{pkg_name}{pkg_version}"
                    else:
                        pkg_spec = pkg_name
                else:
                    # 旧格式：字符串 "ollama>=0.1.0"
                    pkg_spec = str(pkg)
                    # 提取包名（去除版本号）
                    pkg_name = pkg_spec.split(">=")[0].split("==")[0].split("~=")[0].split("!=")[0].strip()
                
                if pkg_spec and pkg_name:
                    success, message = PackageManagerDetector.install_package(
                        pkg_spec, project_dir=self.project_dir
                    )
                    if success:
                        installed_packages.append(pkg_name)
                    else:
                        logger.warning(f"Failed to install dependency {pkg_spec}: {message}")
        
        return installed_packages

    def install_template(self, template_id: str) -> Dict[str, Any]:
        """
        安装模板

        Args:
            template_id: 模板 ID

        Returns:
            包含 success 和 error 的字典
        """
        meta = self.templates.get(template_id)
        if not meta:
            return {
                'success': False,
                'error': f'模板 {template_id} 未找到'
            }

        # 内置模板也需要"安装"（标记为已安装状态），但不需要下载文件
        if meta.source == "builtin":
            if meta.installed:
                return {
                    'success': True,
                    'message': f'模板 {template_id} 已安装（内置模板）'
                }
            
            # 标记为已安装
            meta.installed = True
            meta.installed_version = meta.version
            meta.install_date = datetime.now()
            
            # 安装模板声明的依赖
            if meta.dependencies:
                installed_packages = self._install_template_dependencies(meta)
                # 记录依赖到配置中
                if hasattr(self, 'config') and self.config:
                    for pkg in installed_packages:
                        self.config.add_template_dependency(meta.id, pkg)
            
            # 保存安装记录
            self._save_install_db()
            
            logger.info(f"Successfully installed built-in template {template_id}")
            return {
                'success': True,
                'message': f'模板 {template_id} 安装成功（内置模板）'
            }

        if meta.installed:
            return {
                'success': True,
                'message': f'模板 {template_id} 已安装'
            }

        # 从远程下载
        if meta.source == "remote" and meta.repo_url:
            success = self._download_template(meta)
            if success:
                return {
                    'success': True,
                    'message': f'模板 {template_id} 安装成功'
                }
            else:
                return {
                    'success': False,
                    'error': f'模板 {template_id} 安装失败'
                }

        return {
            'success': False,
            'error': f'无法安装模板 {template_id}：未知来源'
        }

    def uninstall_template(self, template_id: str) -> Dict[str, Any]:
        """
        卸载模板

        Args:
            template_id: 模板 ID

        Returns:
            包含 success 和 error 的字典
        """
        meta = self.templates.get(template_id)
        if not meta:
            return {
                'success': False,
                'error': f'模板 {template_id} 未找到'
            }

        if meta.source == "builtin":
            return {
                'success': False,
                'error': f'无法卸载内置模板 {template_id}'
            }

        if not meta.installed:
            return {
                'success': True,
                'message': f'模板 {template_id} 未安装'
            }

        # 删除本地文件
        if meta.local_path and meta.local_path.exists():
            try:
                if meta.local_path.is_dir():
                    shutil.rmtree(meta.local_path)
                else:
                    meta.local_path.unlink()

                # 更新元数据
                meta.installed = False
                meta.installed_version = None
                meta.install_date = None
                meta.local_path = None

                # 清理依赖记录
                if hasattr(self, 'config') and self.config:
                    template_deps = self.config.get_template_dependencies(template_id)
                    for pkg in template_deps:
                        self.config.remove_template_dependency(template_id, pkg)
                    
                    # 检查是否有未使用的依赖（可选：根据配置决定是否卸载）
                    auto_remove = self.config.get_setting('auto_remove_dependencies', False)
                    if auto_remove:
                        unused_deps = self.config.get_unused_dependencies(template_id)
                        if unused_deps:
                            logger.info(f"Found unused dependencies after uninstalling {template_id}: {unused_deps}")
                            # 注意：这里只记录日志，不自动卸载，因为用户可能手动安装了这些包
                            # 如果需要卸载，可以通过 API 或配置选项来触发

                # 保存安装记录
                self._save_install_db()

                logger.info(f"Successfully uninstalled template {template_id}")
                return {
                    'success': True,
                    'message': f'模板 {template_id} 卸载成功'
                }

            except Exception as e:
                logger.error(f"Failed to uninstall template {template_id}: {e}")
                return {
                    'success': False,
                    'error': f'卸载失败: {str(e)}'
                }

        return {
            'success': False,
            'error': f'模板 {template_id} 的本地文件不存在'
        }

    def list_all(self, filters: Optional[Dict[str, Any]] = None) -> List[TemplateMetadata]:
        """
        列出所有模板

        Args:
            filters: 过滤条件，例如 {"installed": True, "tags": ["report"]}

        Returns:
            模板列表
        """
        templates = list(self.templates.values())

        if not filters:
            return templates

        # 应用过滤器
        filtered = []
        for template in templates:
            match = True

            # 按安装状态过滤
            if "installed" in filters and template.installed != filters["installed"]:
                match = False

            # 按标签过滤
            if "tags" in filters:
                filter_tags = set(filters["tags"])
                template_tags = set(template.tags)
                if not filter_tags.intersection(template_tags):
                    match = False

            # 按作者过滤
            if "author" in filters and template.author != filters["author"]:
                match = False

            # 按来源过滤
            if "source" in filters and template.source != filters["source"]:
                match = False

            if match:
                filtered.append(template)

        return filtered

    def get_template(self, template_id: str) -> Optional[TemplateMetadata]:
        """获取模板元数据"""
        return self.templates.get(template_id)

    def search(self, query: str) -> List[TemplateMetadata]:
        """
        搜索模板

        Args:
            query: 搜索关键词

        Returns:
            匹配的模板列表
        """
        query_lower = query.lower()
        results = []

        for template in self.templates.values():
            # 在名称、描述、标签中搜索
            if (
                query_lower in template.name.lower()
                or query_lower in template.description.lower()
                or any(query_lower in tag.lower() for tag in template.tags)
            ):
                results.append(template)

        return results

    def check_updates(self) -> List[Dict[str, Any]]:
        """
        检查已安装模板的更新

        Returns:
            有更新的模板列表，包含当前版本和最新版本
        """
        updates = []

        for template in self.templates.values():
            if not template.installed:
                continue

            # 比较版本
            installed_version = template.installed_version or "0.0.0"
            latest_version = template.version

            if self._compare_versions(latest_version, installed_version) > 0:
                updates.append(
                    {
                        "template_id": template.id,
                        "name": template.name,
                        "installed_version": installed_version,
                        "latest_version": latest_version,
                    }
                )

        return updates

    def _compare_versions(self, v1: str, v2: str) -> int:
        """
        比较版本号

        Returns:
            1 if v1 > v2, -1 if v1 < v2, 0 if v1 == v2
        """
        try:
            parts1 = [int(x) for x in v1.split(".")]
            parts2 = [int(x) for x in v2.split(".")]

            # 补齐长度
            max_len = max(len(parts1), len(parts2))
            parts1.extend([0] * (max_len - len(parts1)))
            parts2.extend([0] * (max_len - len(parts2)))

            for p1, p2 in zip(parts1, parts2):
                if p1 > p2:
                    return 1
                elif p1 < p2:
                    return -1

            return 0
        except Exception:
            # 如果解析失败，使用字符串比较
            if v1 > v2:
                return 1
            elif v1 < v2:
                return -1
            else:
                return 0
