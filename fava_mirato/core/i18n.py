"""国际化 (i18n) 管理器"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class I18nManager:
    """国际化管理器"""

    def __init__(self, i18n_dir: Optional[Path] = None, default_language: str = "zh_CN"):
        """
        初始化 i18n 管理器

        Args:
            i18n_dir: i18n 文件目录，默认为 fava_mirato/data/i18n
            default_language: 默认语言代码，如 'zh_CN', 'en_US'
        """
        if i18n_dir:
            self.i18n_dir = Path(i18n_dir)
        else:
            self.i18n_dir = Path(__file__).parent.parent / "data" / "i18n"
        
        self.default_language = default_language
        self._translations: Dict[str, Dict[str, Any]] = {}
        self._current_language = default_language

    def set_language(self, language: str) -> None:
        """
        设置当前语言

        Args:
            language: 语言代码，如 'zh_CN', 'en_US'
        """
        self._current_language = language
        if language not in self._translations:
            self._load_language(language)

    def get_language(self) -> str:
        """获取当前语言代码"""
        return self._current_language

    def _load_language(self, language: str) -> bool:
        """
        加载语言文件

        Args:
            language: 语言代码

        Returns:
            是否加载成功
        """
        lang_file = self.i18n_dir / f"{language}.json"
        if not lang_file.exists():
            logger.warning(f"Language file not found: {lang_file}")
            # 如果找不到指定语言，尝试加载默认语言
            if language != self.default_language:
                return self._load_language(self.default_language)
            return False

        try:
            with open(lang_file, "r", encoding="utf-8") as f:
                self._translations[language] = json.load(f)
            logger.info(f"Loaded language: {language}")
            return True
        except Exception as e:
            logger.error(f"Failed to load language file {lang_file}: {e}")
            return False

    def translate(self, key: str, default: Optional[str] = None, **kwargs) -> str:
        """
        翻译键值

        Args:
            key: 翻译键，支持点号分隔的路径，如 'marketplace.title'
            default: 如果找不到翻译，返回的默认值
            **kwargs: 格式化参数

        Returns:
            翻译后的文本
        """
        # 确保当前语言已加载
        if self._current_language not in self._translations:
            self._load_language(self._current_language)

        # 获取翻译
        translations = self._translations.get(self._current_language, {})
        
        # 按点号路径查找
        value = translations
        for part in key.split("."):
            if isinstance(value, dict):
                value = value.get(part)
            else:
                value = None
                break

        # 如果找不到，尝试使用默认语言
        if value is None and self._current_language != self.default_language:
            default_translations = self._translations.get(self.default_language, {})
            value = default_translations
            for part in key.split("."):
                if isinstance(value, dict):
                    value = value.get(part)
                else:
                    value = None
                    break

        # 如果还是找不到，使用默认值或键名
        if value is None:
            if default is not None:
                value = default
            else:
                value = key

        # 格式化（如果提供了参数）
        if kwargs and isinstance(value, str):
            try:
                return value.format(**kwargs)
            except (KeyError, ValueError):
                logger.warning(f"Failed to format translation key '{key}' with args {kwargs}")
                return value

        return str(value)

    def t(self, key: str, default: Optional[str] = None, **kwargs) -> str:
        """
        翻译键值的简写方法

        Args:
            key: 翻译键
            default: 默认值
            **kwargs: 格式化参数

        Returns:
            翻译后的文本
        """
        return self.translate(key, default, **kwargs)

    def get_all_translations(self, language: Optional[str] = None) -> Dict[str, Any]:
        """
        获取指定语言的所有翻译

        Args:
            language: 语言代码，如果为 None 则使用当前语言

        Returns:
            翻译字典
        """
        lang = language or self._current_language
        if lang not in self._translations:
            self._load_language(lang)
        return self._translations.get(lang, {})


# 全局 i18n 管理器实例
_global_i18n: Optional[I18nManager] = None


def get_i18n(language: Optional[str] = None) -> I18nManager:
    """
    获取全局 i18n 管理器实例

    Args:
        language: 语言代码，如果提供则设置当前语言

    Returns:
        I18nManager 实例
    """
    global _global_i18n
    if _global_i18n is None:
        _global_i18n = I18nManager()
    
    if language:
        _global_i18n.set_language(language)
    
    return _global_i18n


def set_global_i18n(i18n: I18nManager) -> None:
    """
    设置全局 i18n 管理器实例

    Args:
        i18n: I18nManager 实例
    """
    global _global_i18n
    _global_i18n = i18n

