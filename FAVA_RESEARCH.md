# Fava Trial Balance API 探索总结

## 第一部分: Conversion参数处理机制

### 核心发现

Fava的Trial Balance API通过3个关键步骤处理`conversion`参数:

#### 1. 参数提取 (URL → Python)
**文件**: `/fava/_ctx_globals_class.py`
```python
@cached_property
def conversion(self) -> str:
    return request.args.get("conversion", "") or "at_cost"

@cached_property  
def conv(self) -> Conversion:
    return conversion_from_str(self.conversion)
```
- `g.conversion`: 原始字符串 ("at_cost", "at_value", "units", "USD,EUR")
- `g.conv`: 解析后的Conversion对象
- 默认值: "at_cost" (成本价)

#### 2. 参数解析 (字符串 → Conversion类)
**文件**: `/fava/core/conversion.py`
```python
def conversion_from_str(value: str) -> Conversion:
    if value == "at_cost":
        return AT_COST              # 成本价
    if value == "at_value":
        return AT_VALUE             # 市场价值
    if value == "units":
        return UNITS                # 原始单位
    return _CurrencyConversion(value)  # 货币转换
```

支持的类型:
| 类型 | 说明 | 实现类 | 计算函数 |
|------|------|--------|---------|
| at_cost | 成本价(默认) | _AtCostConversion | get_cost() |
| at_value | 市场价值 | _AtValueConversion | get_market_value() |
| units | 原始单位 | _UnitsConversion | get_units() |
| USD/EUR | 货币转换 | _CurrencyConversion | convert_position() |

#### 3. 应用转换 (Conversion → 数据)
**文件**: `/fava/core/tree.py`
```python
def serialise_with_context(self) -> SerialisedTreeNode:
    return self.serialise(
        g.conv,                    # 使用解析后的对象
        g.ledger.prices,           # 价格表
        g.filtered.end_date,       # 截止日期
        with_cost=g.conv == AT_VALUE  # 市场价值时同时返回成本
    )
```

### 转换机制详解

#### get_cost() - 成本价计算
```python
# 转换逻辑:
# 如果Position有成本: 成本数值 × 单位数量
# 否则: 返回单位金额
```

#### get_market_value() - 市场价值计算
```python
# 转换优先级:
# 1. 查价格表获取市场汇率
# 2. 如果失败，使用成本价
# 3. 如果无成本，返回单位金额
```

#### convert_position() - 货币转换
```python
# 转换策略:
# 1. 尝试直接转换: USD → EUR (查价格表)
# 2. 如果失败，多级转换: USD → CNY → EUR
# 3. 都失败，返回原始单位
```

### 数据流图

```
HTTP: GET /json/trial_balance?conversion=at_value
           ↓
g.conversion = "at_value"
           ↓
g.conv = AT_VALUE (Conversion对象)
           ↓
get_trial_balance() API
           ↓
ChartApi.hierarchy(g.conv)
           ↓
tree.serialise(conversion=g.conv)
           ↓
cost_or_value(inventory, conversion, prices, date)
           ↓
conversion.apply(inventory, prices, date)
           ↓
get_market_value() 计算
           ↓
返回 SimpleCounterInventory
           ↓
SerialisedTreeNode with 转换后的余额
```

## 第二部分: 账户名显示机制

### 核心发现

Fava通过**提取账户名的最后一段**来进行树形视图展示。

### 账户名结构

```
Assets:银行:招商银行借记卡
  ↓
["Assets", "银行", "招商银行借记卡"]
                     ↑
                  最后一段(显示这个)
```

### 实现方式

#### 后端: 段提取函数
**文件**: `/fava/beans/account.py`
```python
def parent(account: str) -> str | None:
    parts = account.rsplit(":", maxsplit=1)
    return parts[0] if len(parts) == 2 else None

# 使用rsplit从右边分割,maxsplit=1表示只分割一次
# "Assets:银行:招商银行借记卡".rsplit(":", maxsplit=1)
# → ["Assets:银行", "招商银行借记卡"]
# 返回最后一段: "招商银行借记卡"
```

#### 前端: 字符串操作
```javascript
const fullName = "Assets:银行:招商银行借记卡";
const lastSegment = fullName.split(':').pop();
// 显示: "招商银行借记卡"
```

### 树形视图中的应用

```
Assets (根)
├─ 银行
│  └─ 招商银行借记卡  ← 显示最后一段
└─ 现金               ← 显示最后一段
```

### 为什么这样设计?

1. **节省空间**: 避免显示冗余完整路径
2. **清晰层级**: 树结构本身表达了层级关系
3. **多语言支持**: 中文、英文等混合账户名都兼容
4. **简洁优雅**: 利用树形结构的视觉层级

## 第三部分: Mirato的差异化方案

### 在Trial Balance中应用Conversion

#### 完整示例
```python
from fava.core.conversion import conversion_from_str, cost_or_value
from flask import g, request

def get_trial_balance_with_conversion():
    # 1. 获取conversion参数
    conversion_str = request.args.get("conversion", "at_cost")
    conversion = conversion_from_str(conversion_str)
    
    # 2. 获取Tree并应用转换
    root_tree = g.filtered.root_tree
    serialized = root_tree.get("").serialise(
        conversion=conversion,
        prices=g.ledger.prices,
        end=g.filtered.end_date,
        with_cost=(conversion == AT_VALUE),
    )
    
    return {
        "tree": serialized,
        "conversion": conversion_str,
        "date_range": g.filtered.date_range,
    }
```

### 增强账户名显示

#### 方案1: 显示最后一段+完整名称
```python
def enrich_account_node(node):
    """为账户节点添加显示信息"""
    last_segment = node.account.rsplit(":", maxsplit=1)[-1]
    return {
        **node,
        "segment": last_segment,      # 最后一段(用于显示)
        "full_name": node.account,    # 完整路径(用于查询)
    }
```

#### 方案2: 面包屑导航
```python
def get_breadcrumb(account_name, max_depth=2):
    """生成面包屑路径"""
    parts = account_name.split(':')
    display_parts = parts[-max_depth:]
    return ' > '.join(display_parts)

# 示例:
# get_breadcrumb("Assets:银行:招商银行借记卡", 2)
# → "银行 > 招商银行借记卡"
```

#### 方案3: 首字头像
```python
def get_avatar_char(account_name):
    """获取账户头像(首字)"""
    last_segment = account_name.rsplit(":", maxsplit=1)[-1]
    return last_segment[0] if last_segment else "?"

# 示例:
# get_avatar_char("Assets:银行:招商银行借记卡") → "招"
# get_avatar_char("Expenses:交通:地铁") → "地"
```

### 账户别名系统(增值功能)

```python
class AccountAliasManager:
    """账户别名管理"""
    
    def __init__(self):
        self.aliases = {
            "Assets:银行:招商银行借记卡": "招行储蓄",
            "Expenses:交通:地铁": "地铁卡",
        }
    
    def get_display_name(self, account_name):
        """获取显示名称"""
        return self.aliases.get(
            account_name,
            account_name.rsplit(":", maxsplit=1)[-1]
        )
    
    def set_alias(self, account_name, alias):
        """设置别名"""
        self.aliases[account_name] = alias
        self.save_to_config()
    
    def save_to_config(self):
        """保存到配置文件"""
        # 实现配置持久化
        pass
```

## 第四部分: 关键代码位置速查

| 功能 | 文件 | 行号 |
|------|------|------|
| Trial Balance API | json_api.py | 661-680 |
| Conversion参数读取 | _ctx_globals_class.py | 32-40 |
| Conversion解析 | conversion.py | 207-216 |
| Conversion应用 | conversion.py | 219-229 |
| 成本价计算 | conversion.py | 31-38 |
| 市场价值计算 | conversion.py | 41-73 |
| 货币转换 | conversion.py | 76-116 |
| Tree序列化 | tree.py | 62-100 |
| Tree上下文序列化 | tree.py | 102-109 |
| ChartApi | internal_api.py | 165-226 |
| 账户父级提取 | beans/account.py | 20-23 |

## 第五部分: 实现建议

### 优先级1: 完全兼容Fava

1. 直接使用Fava的conversion.py模块
2. 在serialise()时传递conversion对象
3. 支持所有4种转换类型

```python
from fava.core.conversion import conversion_from_str, cost_or_value
# 直接调用,无需重复实现
```

### 优先级2: 账户名优化

1. 实现最后一段显示(与Fava一致)
2. 支持面包屑导航(超越Fava)
3. 首字头像展示(增值特性)

```python
# 利用rsplit实现最后一段提取
def get_last_segment(name):
    return name.rsplit(":", maxsplit=1)[-1]
```

### 优先级3: 增值特性

1. 账户别名系统
2. 自定义转换规则
3. 转换历史记录

## 第六部分: 测试数据

### Trial Balance转换示例

假设账户余额:
- Assets:CNY_Bank = 10000 CNY (成本: 10000 CNY)
- Assets:USD_Bank = 1000 USD (成本: 6500 CNY, 当前汇率: 7.0)

#### Scenario: at_cost
```
Assets: 10000 CNY + 7000 CNY = 17000 CNY
```

#### Scenario: at_value
```
Assets: 10000 CNY + 7000 CNY = 17000 CNY
(因为查不到当前汇率,降级到成本价)
```

#### Scenario: conversion="USD"
```
Assets: 1428.57 USD + 1000 USD = 2428.57 USD
(10000 CNY ÷ 7.0 = 1428.57 USD)
```

