"""包管理器检测和安装工具"""

from __future__ import annotations

import logging
import subprocess
import shutil
from pathlib import Path
from typing import Optional, Dict, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class PackageManager(Enum):
    """包管理器类型"""
    UV = "uv"
    PIP = "pip"
    UNKNOWN = "unknown"


class PackageManagerDetector:
    """包管理器检测器"""

    @staticmethod
    def detect(project_dir: Optional[Path] = None) -> Tuple[PackageManager, Optional[str]]:
        """
        检测项目使用的包管理器

        Args:
            project_dir: 项目目录，如果为 None 则使用当前工作目录

        Returns:
            (包管理器类型, 命令路径)
        """
        if project_dir is None:
            project_dir = Path.cwd()

        # 检查 uv
        uv_cmd = shutil.which("uv")
        if uv_cmd:
            # 检查是否有 uv.lock 或 pyproject.toml
            if (project_dir / "uv.lock").exists() or (project_dir / "pyproject.toml").exists():
                logger.info("Detected uv package manager")
                return PackageManager.UV, uv_cmd

        # 检查 pip
        pip_cmd = shutil.which("pip")
        if pip_cmd:
            # 检查是否有 requirements.txt
            if (project_dir / "requirements.txt").exists():
                logger.info("Detected pip package manager (requirements.txt found)")
                return PackageManager.PIP, pip_cmd

        # 如果找到 uv，优先使用
        if uv_cmd:
            logger.info("Using uv (found in PATH)")
            return PackageManager.UV, uv_cmd

        # 如果找到 pip，使用 pip
        if pip_cmd:
            logger.info("Using pip (found in PATH)")
            return PackageManager.PIP, pip_cmd

        logger.warning("No package manager detected, defaulting to pip")
        return PackageManager.UNKNOWN, None

    @staticmethod
    def install_package(
        package_spec: str,
        package_manager: Optional[PackageManager] = None,
        cmd_path: Optional[str] = None,
        project_dir: Optional[Path] = None,
    ) -> Tuple[bool, str]:
        """
        安装 Python 包

        Args:
            package_spec: 包规格，如 "ollama>=0.1.0" 或 "pandas"
            package_manager: 包管理器类型，如果为 None 则自动检测
            cmd_path: 命令路径，如果为 None 则自动查找
            project_dir: 项目目录

        Returns:
            (是否成功, 输出消息)
        """
        if package_manager is None or cmd_path is None:
            package_manager, cmd_path = PackageManagerDetector.detect(project_dir)

        if package_manager == PackageManager.UNKNOWN or cmd_path is None:
            return False, "No package manager available"

        try:
            if package_manager == PackageManager.UV:
                # uv add package
                cmd = [cmd_path, "add", package_spec]
            else:
                # pip install package
                cmd = [cmd_path, "install", package_spec]

            logger.info(f"Installing {package_spec} using {package_manager.value}: {' '.join(cmd)}")
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True,
                cwd=project_dir,
            )
            return True, result.stdout

        except subprocess.CalledProcessError as e:
            error_msg = e.stderr or e.stdout or str(e)
            logger.error(f"Failed to install {package_spec}: {error_msg}")
            return False, error_msg
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error installing {package_spec}: {error_msg}")
            return False, error_msg

    @staticmethod
    def install_packages(
        packages: list[str],
        package_manager: Optional[PackageManager] = None,
        cmd_path: Optional[str] = None,
        project_dir: Optional[Path] = None,
    ) -> Dict[str, Tuple[bool, str]]:
        """
        安装多个 Python 包

        Args:
            packages: 包规格列表
            package_manager: 包管理器类型
            cmd_path: 命令路径
            project_dir: 项目目录

        Returns:
            {package: (success, message)}
        """
        if package_manager is None or cmd_path is None:
            package_manager, cmd_path = PackageManagerDetector.detect(project_dir)

        results = {}
        for pkg_spec in packages:
            success, message = PackageManagerDetector.install_package(
                pkg_spec, package_manager, cmd_path, project_dir
            )
            results[pkg_spec] = (success, message)

        return results

