"""模板管理器 - 从 GitHub 等源获取查询模板"""

import requests
import yaml
import json
from typing import Dict, List, Any, Optional
from pathlib import Path
import os


class TemplateManager:
    """管理查询模板"""

    def __init__(self, template_repo: Optional[str] = None):
        """
        初始化模板管理器
        
        Args:
            template_repo: GitHub 仓库 URL，例如 "https://github.com/user/repo"
        """
        self.template_repo = template_repo or os.getenv(
            "FAVA_MIRATO_TEMPLATE_REPO",
            None  # 默认不设置，使用本地模板
        )
        self.local_templates_dir = Path.home() / ".fava-mirato" / "templates"
        self.local_templates_dir.mkdir(parents=True, exist_ok=True)
        
        # 本地示例模板目录
        self._package_dir = Path(__file__).parent
        self.local_examples_dir = self._package_dir / "templates" / "examples"

    def fetch_template_from_github(
        self, 
        repo_path: str, 
        branch: str = "main"
    ) -> Optional[Dict[str, Any]]:
        """
        从 GitHub 获取模板文件
        
        Args:
            repo_path: 仓库中的文件路径，例如 "templates/account-balance.yaml"
            branch: 分支名称
            
        Returns:
            模板字典或 None
        """
        # 转换 GitHub URL 为 API URL
        if "github.com" in self.template_repo:
            if not self.template_repo.startswith("http"):
                self.template_repo = f"https://{self.template_repo}"
            
            # 提取仓库路径
            if "github.com" in self.template_repo:
                parts = self.template_repo.replace("https://github.com/", "").split("/")
                if len(parts) >= 2:
                    owner, repo = parts[0], parts[1]
                    api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{repo_path}?ref={branch}"
                else:
                    return None
            else:
                api_url = f"{self.template_repo}/contents/{repo_path}?ref={branch}"
        else:
            api_url = f"{self.template_repo}/contents/{repo_path}?ref={branch}"

        try:
            response = requests.get(api_url, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            # GitHub API 返回 base64 编码的内容
            if "content" in data:
                import base64
                content = base64.b64decode(data["content"]).decode("utf-8")
                
                # 解析 YAML 或 JSON
                if repo_path.endswith(".yaml") or repo_path.endswith(".yml"):
                    return yaml.safe_load(content)
                elif repo_path.endswith(".json"):
                    return json.loads(content)
                else:
                    # 尝试作为文本处理
                    return {"bql": content.strip()}
            
            return None
        except Exception as e:
            print(f"获取模板失败: {e}")
            return None

    def list_local_templates(self) -> List[Dict[str, Any]]:
        """
        列出本地示例模板
        
        Returns:
            模板列表
        """
        templates = []
        
        # 列出本地示例模板
        if self.local_examples_dir.exists():
            for template_file in self.local_examples_dir.glob("*.yaml"):
                templates.append({
                    "name": template_file.name,
                    "path": f"examples/{template_file.name}",
                    "size": template_file.stat().st_size,
                    "source": "local",
                })
            for template_file in self.local_examples_dir.glob("*.yml"):
                templates.append({
                    "name": template_file.name,
                    "path": f"examples/{template_file.name}",
                    "size": template_file.stat().st_size,
                    "source": "local",
                })
        
        return templates

    def list_templates_from_github(
        self, 
        templates_dir: str = "templates",
        branch: str = "main"
    ) -> List[Dict[str, Any]]:
        """
        列出 GitHub 仓库中的所有模板
        
        Args:
            templates_dir: 模板目录路径
            branch: 分支名称
            
        Returns:
            模板列表
        """
        if not self.template_repo:
            return []
            
        # 构建 API URL
        if "github.com" in self.template_repo:
            parts = self.template_repo.replace("https://github.com/", "").split("/")
            if len(parts) >= 2:
                owner, repo = parts[0], parts[1]
                api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{templates_dir}?ref={branch}"
            else:
                return []
        else:
            api_url = f"{self.template_repo}/contents/{templates_dir}?ref={branch}"

        try:
            response = requests.get(api_url, timeout=10)
            response.raise_for_status()
            files = response.json()
            
            templates = []
            for file_info in files:
                if file_info["type"] == "file" and (
                    file_info["name"].endswith(".yaml") or 
                    file_info["name"].endswith(".yml") or
                    file_info["name"].endswith(".json")
                ):
                    templates.append({
                        "name": file_info["name"],
                        "path": file_info["path"],
                        "size": file_info["size"],
                        "url": file_info["download_url"],
                        "source": "github",
                    })
            
            return templates
        except Exception as e:
            print(f"列出模板失败: {e}")
            return []

    def load_template(self, template_path: str) -> Optional[Dict[str, Any]]:
        """
        加载模板（优先从本地示例，然后本地缓存，最后从 GitHub）
        
        Args:
            template_path: 模板路径（可以是本地路径或 GitHub 路径）
            
        Returns:
            模板字典
        """
        # 1. 先尝试本地示例模板
        if template_path.startswith("examples/"):
            example_path = self._package_dir / "templates" / template_path
            if example_path.exists():
                try:
                    if template_path.endswith(".yaml") or template_path.endswith(".yml"):
                        with open(example_path, "r", encoding="utf-8") as f:
                            return yaml.safe_load(f)
                    elif template_path.endswith(".json"):
                        with open(example_path, "r", encoding="utf-8") as f:
                            return json.load(f)
                except Exception as e:
                    print(f"加载示例模板失败: {e}")
        
        # 2. 尝试本地缓存文件
        local_path = self.local_templates_dir / template_path
        if local_path.exists():
            try:
                if template_path.endswith(".yaml") or template_path.endswith(".yml"):
                    with open(local_path, "r", encoding="utf-8") as f:
                        return yaml.safe_load(f)
                elif template_path.endswith(".json"):
                    with open(local_path, "r", encoding="utf-8") as f:
                        return json.load(f)
            except Exception as e:
                print(f"加载本地模板失败: {e}")
        
        # 3. 从 GitHub 获取
        if self.template_repo:
            template = self.fetch_template_from_github(template_path)
            if template:
                # 缓存到本地
                local_path.parent.mkdir(parents=True, exist_ok=True)
                if template_path.endswith(".yaml") or template_path.endswith(".yml"):
                    with open(local_path, "w", encoding="utf-8") as f:
                        yaml.dump(template, f, allow_unicode=True)
                elif template_path.endswith(".json"):
                    with open(local_path, "w", encoding="utf-8") as f:
                        json.dump(template, f, indent=2, ensure_ascii=False)
                return template
        
        return None

    def render_template(
        self, 
        template: Dict[str, Any], 
        variables: Dict[str, Any]
    ) -> str:
        """
        渲染模板，替换变量
        
        Args:
            template: 模板字典
            variables: 变量字典（包含 accounts, commodities 等）
            
        Returns:
            渲染后的 BQL 查询字符串
        """
        bql = template.get("bql", "")
        
        # 简单的变量替换
        # 支持 {{variable}} 和 {{variable.name}} 格式
        import re
        
        def replace_var(match):
            var_path = match.group(1).strip()
            parts = var_path.split(".")
            
            value = variables
            for part in parts:
                if isinstance(value, dict):
                    value = value.get(part)
                elif isinstance(value, list) and part.isdigit():
                    value = value[int(part)] if int(part) < len(value) else None
                else:
                    return match.group(0)  # 找不到变量，保持原样
            
            return str(value) if value is not None else ""
        
        # 替换 {{variable}} 格式
        bql = re.sub(r"\{\{([^}]+)\}\}", replace_var, bql)
        
        return bql

