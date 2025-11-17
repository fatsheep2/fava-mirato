"""
账户名称显示工具模块

基于Fava的实现原理，提供账户名显示和处理的实用函数。
这是Mirato针对Fava功能的学习和增强实现。
"""

from typing import Optional, List, Dict, Any
from functools import lru_cache


class AccountDisplayUtils:
    """账户名称显示工具类"""
    
    @staticmethod
    def get_last_segment(account_name: str) -> str:
        """
        提取账户名称的最后一段
        
        这是Fava核心显示逻辑，使用rsplit实现。
        
        Args:
            account_name: 完整账户路径，如 "Assets:银行:招商银行借记卡"
        
        Returns:
            账户名的最后一段，如 "招商银行借记卡"
        
        Examples:
            >>> AccountDisplayUtils.get_last_segment("Assets:银行:招商银行借记卡")
            '招商银行借记卡'
            
            >>> AccountDisplayUtils.get_last_segment("Assets:现金")
            '现金'
            
            >>> AccountDisplayUtils.get_last_segment("Expenses")
            'Expenses'
        """
        parts = account_name.rsplit(":", maxsplit=1)
        return parts[-1] if parts else account_name
    
    @staticmethod
    def get_parent_account(account_name: str) -> Optional[str]:
        """
        获取账户的父账户
        
        这是Fava beans.account.parent()函数的实现。
        
        Args:
            account_name: 完整账户路径
        
        Returns:
            父账户名称，或None如果没有父账户
        
        Examples:
            >>> AccountDisplayUtils.get_parent_account("Assets:银行:招商银行借记卡")
            'Assets:银行'
            
            >>> AccountDisplayUtils.get_parent_account("Assets")
            None
        """
        parts = account_name.rsplit(":", maxsplit=1)
        return parts[0] if len(parts) == 2 else None
    
    @staticmethod
    def get_root_account(account_name: str) -> str:
        """
        获取账户的根类别
        
        Args:
            account_name: 完整账户路径
        
        Returns:
            根账户名称，如 "Assets", "Expenses"
        
        Examples:
            >>> AccountDisplayUtils.get_root_account("Assets:银行:招商银行借记卡")
            'Assets'
        """
        parts = account_name.split(":", maxsplit=1)
        return parts[0]
    
    @staticmethod
    def get_account_depth(account_name: str) -> int:
        """
        获取账户的深度级别
        
        Args:
            account_name: 完整账户路径
        
        Returns:
            账户深度，如 "Assets:银行:招商银行借记卡" 返回 3
        
        Examples:
            >>> AccountDisplayUtils.get_account_depth("Assets:银行:招商银行借记卡")
            3
            
            >>> AccountDisplayUtils.get_account_depth("Assets")
            1
        """
        return len(account_name.split(":"))
    
    @staticmethod
    def get_breadcrumb(account_name: str, max_depth: int = 2, separator: str = " > ") -> str:
        """
        获取账户的面包屑路径
        
        这是对Fava基础功能的增强，支持可配置的深度和分隔符。
        
        Args:
            account_name: 完整账户路径
            max_depth: 最多显示的层级数 (负数表示全部)
            separator: 分隔符
        
        Returns:
            面包屑路径字符串
        
        Examples:
            >>> AccountDisplayUtils.get_breadcrumb("Assets:银行:招商银行借记卡", 2)
            '银行 > 招商银行借记卡'
            
            >>> AccountDisplayUtils.get_breadcrumb("Assets:银行:招商银行借记卡", -1)
            'Assets > 银行 > 招商银行借记卡'
        """
        parts = account_name.split(":")
        if max_depth > 0:
            display_parts = parts[-max_depth:]
        else:
            display_parts = parts
        return separator.join(display_parts)
    
    @staticmethod
    def get_account_segments(account_name: str) -> List[str]:
        """
        获取账户路径的所有段
        
        Args:
            account_name: 完整账户路径
        
        Returns:
            账户段列表
        
        Examples:
            >>> AccountDisplayUtils.get_account_segments("Assets:银行:招商银行借记卡")
            ['Assets', '银行', '招商银行借记卡']
        """
        return account_name.split(":")
    
    @staticmethod
    def get_first_char(account_name: str) -> str:
        """
        获取账户显示名称的首个字符
        
        适用于生成头像或简称。
        
        Args:
            account_name: 完整账户路径
        
        Returns:
            账户最后一段的首字，或'?' 如果为空
        
        Examples:
            >>> AccountDisplayUtils.get_first_char("Assets:银行:招商银行借记卡")
            '招'
            
            >>> AccountDisplayUtils.get_first_char("Expenses:交通:地铁")
            '地'
        """
        last_segment = AccountDisplayUtils.get_last_segment(account_name)
        return last_segment[0] if last_segment else "?"
    
    @staticmethod
    def is_child_of(account_name: str, parent_name: str) -> bool:
        """
        检查账户是否为指定账户的子账户
        
        Args:
            account_name: 要检查的账户
            parent_name: 父账户名称
        
        Returns:
            True如果account_name是parent_name的子账户
        
        Examples:
            >>> AccountDisplayUtils.is_child_of("Assets:银行:招商银行借记卡", "Assets:银行")
            True
            
            >>> AccountDisplayUtils.is_child_of("Assets:银行", "Assets")
            True
            
            >>> AccountDisplayUtils.is_child_of("Assets", "Expenses")
            False
        """
        if account_name == parent_name:
            return True
        parent_prefix = parent_name + ":"
        return account_name.startswith(parent_prefix)


class AccountAliasManager:
    """
    账户别名管理器
    
    这是Mirato相对于Fava的增值功能。
    允许为账户设置自定义显示名称，支持持久化到配置文件。
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化别名管理器
        
        Args:
            config: 配置字典，包含 'aliases' 键
        """
        self.aliases: Dict[str, str] = {}
        if config and 'aliases' in config:
            self.aliases = config['aliases'].copy()
    
    def set_alias(self, account_name: str, display_name: str) -> None:
        """
        为账户设置别名
        
        Args:
            account_name: 完整账户路径
            display_name: 自定义显示名称
        
        Examples:
            >>> manager = AccountAliasManager()
            >>> manager.set_alias("Assets:银行:招商银行借记卡", "招行储蓄卡")
        """
        self.aliases[account_name] = display_name
    
    def get_display_name(self, account_name: str) -> str:
        """
        获取账户的显示名称
        
        优先返回别名，如果没有别名则返回最后一段。
        
        Args:
            account_name: 完整账户路径
        
        Returns:
            显示名称
        
        Examples:
            >>> manager = AccountAliasManager()
            >>> manager.set_alias("Assets:银行:招商银行借记卡", "招行储蓄卡")
            >>> manager.get_display_name("Assets:银行:招商银行借记卡")
            '招行储蓄卡'
            
            >>> manager.get_display_name("Assets:现金")
            '现金'  # 返回最后一段
        """
        if account_name in self.aliases:
            return self.aliases[account_name]
        return AccountDisplayUtils.get_last_segment(account_name)
    
    def remove_alias(self, account_name: str) -> None:
        """
        移除账户的别名
        
        Args:
            account_name: 完整账户路径
        """
        self.aliases.pop(account_name, None)
    
    def has_alias(self, account_name: str) -> bool:
        """
        检查账户是否有别名
        
        Args:
            account_name: 完整账户路径
        
        Returns:
            True 如果有别名
        """
        return account_name in self.aliases
    
    def get_aliases(self) -> Dict[str, str]:
        """
        获取所有别名
        
        Returns:
            别名字典
        """
        return self.aliases.copy()
    
    def to_config(self) -> Dict[str, Any]:
        """
        将别名转换为配置格式
        
        Returns:
            配置字典
        """
        return {'aliases': self.aliases.copy()}


# 使用示例和测试
if __name__ == "__main__":
    # 基础功能测试
    utils = AccountDisplayUtils()
    
    test_account = "Assets:银行:招商银行借记卡"
    
    print("=== 账户名显示工具测试 ===")
    print(f"完整账户: {test_account}")
    print(f"最后一段: {utils.get_last_segment(test_account)}")
    print(f"父账户: {utils.get_parent_account(test_account)}")
    print(f"根账户: {utils.get_root_account(test_account)}")
    print(f"深度: {utils.get_account_depth(test_account)}")
    print(f"面包屑: {utils.get_breadcrumb(test_account, 2)}")
    print(f"首字: {utils.get_first_char(test_account)}")
    print(f"所有段: {utils.get_account_segments(test_account)}")
    
    # 别名管理器测试
    print("\n=== 别名管理器测试 ===")
    manager = AccountAliasManager()
    manager.set_alias(test_account, "招行储蓄卡")
    manager.set_alias("Expenses:交通:地铁", "地铁卡")
    
    print(f"招行别名: {manager.get_display_name('Assets:银行:招商银行借记卡')}")
    print(f"现金显示: {manager.get_display_name('Assets:现金')}")
    print(f"地铁别名: {manager.get_display_name('Expenses:交通:地铁')}")
    print(f"所有别名: {manager.get_aliases()}")
