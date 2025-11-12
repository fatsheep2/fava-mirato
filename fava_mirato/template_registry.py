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
    author: Optional[str] = None
    license: str = "MIT"
    tags: List[str] = field(default_factory=list)
    dependencies: Dict[str, Any] = field(default_factory=dict)
    capabilities: Dict[str, bool] = field(default_factory=dict)
    homepage: Optional[str] = None
    screenshots: List[str] = field(default_factory=list)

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
        return cls(
            id=data["id"],
            version=data.get("version", "1.0.0"),
            name=data.get("name", data["id"]),
            name_i18n=data.get("name_i18n", {}),
            description=data.get("description", ""),
            author=data.get("author"),
            license=data.get("license", "MIT"),
            tags=data.get("tags", []),
            dependencies=data.get("dependencies", {}),
            capabilities=data.get("capabilities", {}),
            homepage=data.get("homepage"),
            screenshots=data.get("screenshots", []),
        )

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "version": self.version,
            "name": self.name,
            "name_i18n": self.name_i18n,
            "description": self.description,
            "author": self.author,
            "license": self.license,
            "tags": self.tags,
            "dependencies": self.dependencies,
            "capabilities": self.capabilities,
            "homepage": self.homepage,
            "screenshots": self.screenshots,
            "source": self.source,
            "installed": self.installed,
            "installed_version": self.installed_version,
            "repo_url": self.repo_url,
            "install_date": self.install_date.isoformat() if self.install_date else None,
        }


class TemplateRegistry:
    """模板注册中心"""

    def __init__(
        self,
        local_dir: Optional[Path] = None,
        package_dir: Optional[Path] = None,
        remote_repos: Optional[List[str]] = None,
    ):
        """
        初始化模板注册中心

        Args:
            local_dir: 用户本地模板目录 (~/.fava-mirato/templates)
            package_dir: 插件内置模板目录 (fava_mirato/templates/marketplace)
            remote_repos: 远程模板仓库列表
        """
        # 用户本地模板目录
        self.local_dir = local_dir or (Path.home() / ".fava-mirato" / "templates")
        self.local_dir.mkdir(parents=True, exist_ok=True)

        # 插件内置模板目录
        self.package_dir = package_dir or (
            Path(__file__).parent / "templates" / "marketplace"
        )

        # 远程仓库列表
        self.remote_repos = remote_repos or []

        # 模板索引 {template_id: TemplateMetadata}
        self.templates: Dict[str, TemplateMetadata] = {}

        # 安装记录文件
        self.install_db_path = self.local_dir.parent / "installed.json"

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
                    meta = TemplateMetadata(
                        id=data["id"],
                        version=data.get("version", "1.0.0"),
                        name=data.get("title", data["id"]),
                        description=data.get("description", ""),
                        source=source,
                        installed=source in ("builtin", "installed"),
                        local_path=json_file,
                    )
                    found_templates.append(meta)
                    self.templates[meta.id] = meta
            except Exception as e:
                logger.warning(f"Failed to load template {json_file}: {e}")

        # 扫描目录格式的模板（有 manifest.json）
        for template_dir in directory.iterdir():
            if not template_dir.is_dir():
                continue

            manifest_path = template_dir / "manifest.json"
            if not manifest_path.exists():
                continue

            try:
                with open(manifest_path, "r", encoding="utf-8") as f:
                    manifest_data = json.load(f)

                meta = TemplateMetadata.from_dict(manifest_data)
                meta.source = source
                meta.installed = source in ("builtin", "installed")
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
        """安装 Python 依赖"""
        try:
            logger.info(f"Installing Python requirements from {requirements_file}")
            subprocess.run(
                ["pip", "install", "-r", str(requirements_file)],
                check=True,
                capture_output=True,
                text=True,
            )
        except subprocess.CalledProcessError as e:
            logger.warning(f"Failed to install Python requirements: {e.stderr}")

    def uninstall_template(self, template_id: str) -> bool:
        """
        卸载模板

        Args:
            template_id: 模板 ID

        Returns:
            是否卸载成功
        """
        meta = self.templates.get(template_id)
        if not meta:
            logger.error(f"Template {template_id} not found")
            return False

        if meta.source == "builtin":
            logger.error(f"Cannot uninstall built-in template {template_id}")
            return False

        if not meta.installed:
            logger.info(f"Template {template_id} is not installed")
            return True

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

                # 保存安装记录
                self._save_install_db()

                logger.info(f"Successfully uninstalled template {template_id}")
                return True

            except Exception as e:
                logger.error(f"Failed to uninstall template {template_id}: {e}")
                return False

        return False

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
