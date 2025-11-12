"""Fava Mirato Plugin - 灵活的 BQL 查询和报表生成插件"""

__version__ = "0.1.0"

# 导入扩展类，让 Fava 能够发现它
# Fava 会扫描模块中所有继承自 FavaExtensionBase 的类
from fava_mirato.core.plugin import MiratoExtension

# 尝试在模块级别注册路由（如果应用上下文可用）
# 这样可以确保路由在应用启动前注册
try:
    from flask import has_app_context, current_app
    if has_app_context():
        try:
            from fava_mirato.core.routes import register_routes
            # 尝试获取扩展实例并注册路由
            # 注意：此时扩展可能还没有初始化，所以这里只是尝试
            pass  # 暂时不在这里注册，因为扩展实例可能还不存在
        except Exception:
            pass
except Exception:
    pass

# 显式导出，确保 Fava 能够找到
__all__ = ["MiratoExtension"]
