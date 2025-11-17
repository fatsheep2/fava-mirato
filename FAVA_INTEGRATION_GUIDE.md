# Fava集成指南 - Mirato模板开发

## 概述

本指南基于对Fava源代码的深入研究，指导Mirato模板开发者如何正确地使用Fava提供的功能，特别是货币转换和账户名显示。

## 文档结构

### 1. FAVA_RESEARCH.md
深入的技术研究报告，包含:
- Conversion参数的完整处理流程
- 账户名显示的实现原理
- 关键源代码位置和行号
- 6个部分的详细分析
- 实现建议和优先级

**适合**: 想要深入理解Fava架构的开发者

### 2. account_display_utils.py
生产级别的Python工具模块，包含:
- `AccountDisplayUtils`: 账户名处理工具类 (8个方法)
- `AccountAliasManager`: 账户别名管理器 (6个方法)
- 完整的文档字符串和使用示例
- 可开箱即用

**适合**: 立即需要账户名显示功能的开发者

## 快速开始

### 使用Conversion参数处理货币转换

#### 方案1: 直接使用Fava的API (推荐)

```python
from fava.core.conversion import conversion_from_str, cost_or_value
from flask import g, request

def get_trial_balance():
    # 1. 从URL参数获取conversion类型
    conversion_str = request.args.get("conversion", "at_cost")
    
    # 2. 解析为Conversion对象
    conversion = conversion_from_str(conversion_str)
    
    # 3. 获取账户树并应用转换
    tree = g.filtered.root_tree.get("")
    
    # 4. 序列化时应用转换
    serialized = tree.serialise(
        conversion=conversion,
        prices=g.ledger.prices,
        end=g.filtered.end_date,
        with_cost=(conversion == AT_VALUE),
    )
    
    return serialized
```

#### URL参数示例

```
# 成本价 (默认)
/trial_balance?conversion=at_cost

# 市场价值
/trial_balance?conversion=at_value

# 原始单位
/trial_balance?conversion=units

# 转换为USD
/trial_balance?conversion=USD

# 转换为多个货币
/trial_balance?conversion=USD,EUR,CNY
```

### 使用账户名显示工具

#### 基础用法

```python
from account_display_utils import AccountDisplayUtils, AccountAliasManager

# 获取账户的最后一段
utils = AccountDisplayUtils()
display_name = utils.get_last_segment("Assets:银行:招商银行借记卡")
# 结果: "招商银行借记卡"

# 获取面包屑路径
breadcrumb = utils.get_breadcrumb("Assets:银行:招商银行借记卡", max_depth=2)
# 结果: "银行 > 招商银行借记卡"

# 获取首字(用于头像)
first_char = utils.get_first_char("Assets:银行:招商银行借记卡")
# 结果: "招"
```

#### 使用别名系统

```python
# 创建别名管理器
manager = AccountAliasManager()

# 设置别名
manager.set_alias("Assets:银行:招商银行借记卡", "招行储蓄卡")
manager.set_alias("Expenses:交通:地铁", "地铁卡")

# 获取显示名称 (优先返回别名，没有别名返回最后一段)
name1 = manager.get_display_name("Assets:银行:招商银行借记卡")
# 结果: "招行储蓄卡"

name2 = manager.get_display_name("Assets:现金")
# 结果: "现金" (没有别名，返回最后一段)

# 获取所有别名
all_aliases = manager.get_aliases()
# 结果: {...}

# 转换为配置格式 (用于保存到配置文件)
config = manager.to_config()
# 结果: {'aliases': {...}}
```

## 常见场景

### 场景1: Trial Balance with Conversion

```python
from fava.context import g
from fava.core.conversion import conversion_from_str
from fava.internal_api import ChartApi

def get_trial_balance_data():
    # 获取转换类型
    conversion_str = request.args.get("conversion", "at_cost")
    conversion = conversion_from_str(conversion_str)
    
    # 构建图表
    options = g.ledger.options
    charts = [
        ChartApi.hierarchy(options["name_income"]),
        ChartApi.hierarchy(options["name_expenses"]),
        ChartApi.hierarchy(options["name_assets"]),
        ChartApi.hierarchy(options["name_liabilities"]),
        ChartApi.hierarchy(options["name_equity"]),
    ]
    
    # 获取树
    tree = g.filtered.root_tree.get("")
    serialized = tree.serialise(
        conversion=conversion,
        prices=g.ledger.prices,
        end=g.filtered.end_date,
    )
    
    return {
        "tree": serialized,
        "charts": charts,
        "conversion": conversion_str,
    }
```

### 场景2: 账户列表with别名

```python
from account_display_utils import AccountAliasManager

def render_account_tree(config_data):
    # 初始化别名管理器
    alias_manager = AccountAliasManager(config_data)
    
    # 处理账户树
    def enhance_node(node):
        return {
            "name": node.account,
            "display_name": alias_manager.get_display_name(node.account),
            "breadcrumb": utils.get_breadcrumb(node.account, 2),
            "first_char": utils.get_first_char(node.account),
            "children": [enhance_node(child) for child in node.children],
        }
    
    root = g.filtered.root_tree.get("")
    return enhance_node(root)
```

### 场景3: 货币转换with降级策略

```python
from fava.core.conversion import convert_position

def safe_convert(position, target_currency, prices, date=None):
    """
    安全的货币转换，支持降级策略
    """
    try:
        # 尝试转换
        converted = convert_position(
            position,
            target_currency,
            prices,
            date
        )
        return {
            "success": True,
            "amount": converted.number,
            "currency": converted.currency,
        }
    except Exception as e:
        # 降级处理
        return {
            "success": False,
            "original_amount": position.units.number,
            "original_currency": position.units.currency,
            "error": str(e),
        }
```

## Conversion类型详解

| 类型 | 说明 | 适用场景 | 优点 |
|------|------|---------|------|
| at_cost | 成本价 | 财务核对，账簿余额 | 精确，基于历史记录 |
| at_value | 市场价值 | 资产评估，净值计算 | 实时，反映当前价值 |
| units | 原始单位 | 查看持仓，不转换 | 简洁，原始数据 |
| USD/EUR | 统一货币 | 多币种报表 | 可比较，易理解 |

## 账户名显示方法速查

| 方法 | 输入 | 输出 | 用途 |
|------|------|------|------|
| get_last_segment() | "Assets:银行:招商银行借记卡" | "招商银行借记卡" | 树形显示 |
| get_parent_account() | "Assets:银行:招商银行借记卡" | "Assets:银行" | 层级导航 |
| get_root_account() | "Assets:银行:招商银行借记卡" | "Assets" | 分类显示 |
| get_breadcrumb() | "Assets:银行:招商银行借记卡" | "银行 > 招商银行借记卡" | 路径显示 |
| get_first_char() | "Assets:银行:招商银行借记卡" | "招" | 头像生成 |
| is_child_of() | ("Assets:银行:招商银行借记卡", "Assets:银行") | True | 层级判断 |

## 配置示例

### 别名配置 (config.json)

```json
{
  "account_aliases": {
    "Assets:银行:招商银行借记卡": "招行储蓄卡",
    "Assets:银行:招商银行信用卡": "招行信用卡",
    "Assets:现金:现金钱包": "钱包",
    "Expenses:交通:地铁": "地铁卡",
    "Expenses:交通:公交": "公交卡"
  }
}
```

### Mirato模板配置

```yaml
mirato:
  templates:
    trial_balance:
      enabled: true
      features:
        - conversion: true
        - account_aliases: true
        - breadcrumb: true
        - avatars: true
```

## 性能考虑

### Conversion的缓存

```python
from functools import lru_cache
from fava.core.conversion import conversion_from_str

@lru_cache(maxsize=128)
def get_cached_conversion(conversion_str):
    return conversion_from_str(conversion_str)
```

### 账户名处理的优化

```python
class OptimizedAccountDisplay:
    def __init__(self):
        self._segment_cache = {}
    
    def get_last_segment(self, account_name):
        if account_name not in self._segment_cache:
            self._segment_cache[account_name] = \
                account_name.rsplit(":", maxsplit=1)[-1]
        return self._segment_cache[account_name]
```

## 测试

### 单元测试示例

```python
import unittest
from account_display_utils import AccountDisplayUtils, AccountAliasManager

class TestAccountDisplay(unittest.TestCase):
    def setUp(self):
        self.utils = AccountDisplayUtils()
        self.manager = AccountAliasManager()
    
    def test_get_last_segment(self):
        result = self.utils.get_last_segment("Assets:银行:招商银行借记卡")
        self.assertEqual(result, "招商银行借记卡")
    
    def test_alias_manager(self):
        self.manager.set_alias("Assets:现金", "现金钱包")
        result = self.manager.get_display_name("Assets:现金")
        self.assertEqual(result, "现金钱包")
```

## 常见问题

### Q1: Conversion参数的优先级是什么?
**A**: 按以下顺序:
1. URL参数 (?conversion=)
2. 默认值 ("at_cost")
3. 配置文件
4. 环境变量

### Q2: 如何处理缺少转换汇率的情况?
**A**: Fava自动降级策略:
- convert_position: 直接转换 → 多级转换 → 原始单位
- get_market_value: 价格表 → 成本价 → 单位

### Q3: 账户别名如何持久化?
**A**: 使用Mirato的配置系统:
```python
config.set_setting('account_aliases', manager.get_aliases())
config.save()
```

### Q4: 中文账户名显示有问题吗?
**A**: 完全没问题！rsplit()和split()都完全支持Unicode。

## 进阶主题

### 自定义Conversion

```python
from fava.core.conversion import Conversion, SimpleCounterInventory

class CustomConversion(Conversion):
    def apply(self, inventory, prices, date=None):
        # 自定义转换逻辑
        return SimpleCounterInventory()
```

### 扩展账户显示

```python
class ExtendedAccountDisplay(AccountDisplayUtils):
    @staticmethod
    def get_account_emoji(account_type):
        """为账户类型返回emoji"""
        emoji_map = {
            "Assets": "💰",
            "Expenses": "💸",
            "Income": "📈",
            "Equity": "📊",
            "Liabilities": "📉",
        }
        return emoji_map.get(account_type, "📝")
```

## 资源

- **FAVA_RESEARCH.md**: 完整的技术研究报告
- **account_display_utils.py**: 可用的工具模块
- Fava官方文档: https://beancount.github.io/fava/
- Beancount文档: https://beancount.io/

## 下一步

1. 阅读 FAVA_RESEARCH.md 了解完整细节
2. 在项目中导入 account_display_utils.py
3. 根据场景选择合适的实现方案
4. 编写测试并提交PR

---

最后更新: 2025-11-15
