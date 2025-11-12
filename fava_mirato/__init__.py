"""Fava Mirato Plugin - 灵活的 BQL 查询和报表生成插件"""

__version__ = "0.1.0"

# 导入扩展类，让 Fava 能够发现它
# Fava 会扫描模块中所有继承自 FavaExtensionBase 的类
from fava_mirato.core.plugin import MiratoExtension

# 显式导出，确保 Fava 能够找到
__all__ = ["MiratoExtension"]
