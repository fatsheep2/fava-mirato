# 多币种处理解决方案

## 问题分析

在 Beancount 账本中,同一个账户可能包含多种货币的交易,例如:
- `Expenses:Meal:午餐` 可能包含: CNY(人民币)、JPY(日元)、THB(泰铢)、USDT 等

直接对这些不同币种的金额求和是没有意义的,因为:
```
1200 JPY + 35 CNY + 250 THB + 10 USDT = ??? (无法计算)
```

## 解决方案

### 1. 核心思路

**必须先将所有金额转换为统一的目标货币,然后再进行求和。**

```
步骤:
1. 定义汇率 (使用 Price 指令)
2. 选择目标货币 (例如 CNY)
3. 逐笔转换为目标货币
4. 求和得到最终结果
```

### 2. 在 .bean 文件中定义汇率

```beancount
; 定义各币种对人民币的汇率
2024-01-01 price JPY 0.050 CNY    ; 1日元 = 0.05人民币
2024-01-01 price THB 0.20 CNY     ; 1泰铢 = 0.2人民币
2024-01-01 price USDT 7.20 CNY    ; 1 USDT = 7.2人民币

; 汇率会随时间变化
2024-02-01 price JPY 0.051 CNY
2024-02-01 price THB 0.21 CNY
2024-02-01 price USDT 7.25 CNY
```

### 3. 使用 TemplateContext API 进行转换

#### 方法A: 转换单个金额

```python
# 在模板 handler 中
conversion_result = context.convert_amount(
    amount_value=1200,
    from_currency="JPY",
    to_currency="CNY",
    date="2024-01-05"  # 可选,不指定则使用最新汇率
)

if conversion_result["success"]:
    print(f"1200 JPY = {conversion_result['converted_amount']} CNY")
    print(f"汇率: {conversion_result['rate']}")
else:
    print(f"转换失败: {conversion_result['error']}")
```

返回格式:
```python
{
    "success": True,
    "original_amount": 1200.0,
    "original_currency": "JPY",
    "converted_amount": 60.0,
    "converted_currency": "CNY",
    "rate": 0.05,
    "date": "2024-01-05"
}
```

#### 方法B: 转换查询结果

适用于查询结果包含多个币种的情况:

```python
# 执行BQL查询 (按币种分组)
bql = """
SELECT currency, sum(number) AS total
FROM postings
WHERE account = 'Expenses:Meal:午餐'
GROUP BY currency
"""

result = context.execute_bql(bql)

# 转换为统一货币
converted_result = context.convert_query_result(
    query_result=result,
    target_currency="CNY",
    amount_column="total",
    currency_column="currency",
    date=None  # 使用最新汇率
)

# 现在结果中会新增两列: total_converted 和 converted_currency
for row in converted_result["rows"]:
    currency, total, total_cny, _ = row
    print(f"{currency}: {total} -> {total_cny} CNY")
```

### 4. AI 助手集成建议

#### 改进 AI 提示词

在 `handler.py` 的 system_prompt 中添加多币种处理说明:

```python
system_prompt = f"""你是BQL查询专家。

多币种处理:
1. 如果用户查询涉及"总支出"、"总收入"等汇总需求,
   必须按币种分组: GROUP BY currency
2. 返回的BQL应该包含currency列,以便后续转换
3. 示例查询:
   SELECT currency, sum(number) AS total
   FROM postings
   WHERE account ~ '^Expenses:Meal'
   GROUP BY currency

你生成的BQL必须支持多币种场景!
"""
```

#### 在 handler 中处理转换

```python
# 在 AIAssistantHandler.handle_ai_query() 中

# 执行BQL查询后
query_result = context.execute_bql(generated_bql)

if query_result.get('success'):
    # 检查是否需要货币转换
    columns = query_result.get('columns', [])

    # 如果结果包含currency列,自动转换
    if 'currency' in columns:
        # 使用账本的主货币 (operating_currency)
        target_currency = 'CNY'  # 或从配置读取

        query_result = context.convert_query_result(
            query_result=query_result,
            target_currency=target_currency,
            amount_column='total',  # 根据实际列名调整
            currency_column='currency'
        )

        # 在返回给前端时标注已转换
        query_result['_converted'] = True
        query_result['_target_currency'] = target_currency
```

### 5. 完整示例代码

参见 `test_multi_currency.py` 和 `multi_currency_demo.bean`

运行测试:
```bash
source .venv/bin/activate
python3 test_multi_currency.py
```

输出示例:
```
各币种汇总:
----------------------------------------------------------------------
币种         原始金额            转换为CNY
----------------------------------------------------------------------
CNY              120.00          120.00
JPY             3700.00          181.30
THB              550.00          104.50
USDT              18.00          128.70
----------------------------------------------------------------------
✅ 总计 (CNY): 534.50
```

## API 参考

### TemplateContext.convert_amount()

转换单个金额到目标货币。

**参数:**
- `amount_value` (float): 金额数值
- `from_currency` (str): 源货币代码
- `to_currency` (str): 目标货币代码
- `date` (Optional[str]): 转换日期 "YYYY-MM-DD",不指定则用最新汇率

**返回:**
```python
{
    "success": bool,           # 是否成功
    "original_amount": float,  # 原始金额
    "original_currency": str,  # 原始货币
    "converted_amount": float, # 转换后金额
    "converted_currency": str, # 转换后货币
    "rate": float,             # 汇率
    "date": str,               # 使用的日期
    "error": Optional[str]     # 错误信息(如果失败)
}
```

### TemplateContext.convert_query_result()

批量转换查询结果中的金额。

**参数:**
- `query_result` (Dict): execute_bql() 返回的查询结果
- `target_currency` (str): 目标货币
- `amount_column` (str): 金额列名,默认"total"
- `currency_column` (Optional[str]): 货币列名,默认None(自动推断)
- `date` (Optional[str]): 转换日期

**返回:**
扩展的查询结果,新增列:
- `{amount_column}_converted`: 转换后的金额
- `converted_currency`: 转换后的货币

## 最佳实践

### 1. 始终定义汇率

在 .bean 文件中定义所有使用的币种汇率:

```beancount
; 定期更新汇率
2024-01-01 price USD 7.20 CNY
2024-01-01 price JPY 0.050 CNY
2024-01-01 price EUR 7.85 CNY
2024-01-01 price USDT 7.20 CNY
2024-01-01 price BTC 350000 CNY
```

可以使用自动化脚本定期更新汇率。

### 2. 设置主货币

在 .bean 文件开头设置主货币:

```beancount
option "operating_currency" "CNY"
```

所有汇总统计建议转换为主货币。

### 3. BQL 查询模式

涉及多币种的BQL查询应该:

**错误写法:**
```sql
SELECT sum(position) AS total
FROM postings
WHERE account = 'Expenses:Meal:午餐'
```
❌ 返回混合币种字典,无法使用

**正确写法:**
```sql
SELECT currency, sum(number) AS total
FROM postings
WHERE account = 'Expenses:Meal:午餐'
GROUP BY currency
```
✅ 按币种分组,然后在Python层转换

### 4. 前端展示

在前端展示时明确标注:

```
原始: 1200 JPY
转换: 60.00 CNY (@ 0.05)
```

或者显示汇总:
```
总支出: 534.50 CNY
  (包含 CNY 120.00, JPY 3700→181.30, THB 550→104.50, USDT 18→128.70)
```

## 常见问题

### Q1: 如果没有定义汇率怎么办?

A: `convert_amount()` 会返回 `success: False`,需要在代码中处理:

```python
result = context.convert_amount(100, "JPY", "CNY")
if not result["success"]:
    print(f"警告: 无法转换 JPY -> CNY")
    print(f"原因: {result['error']}")
    # 可以使用原始金额或提示用户添加汇率
```

### Q2: 汇率从哪里获取?

A: 有几种方式:
1. 手动在 .bean 文件中添加 `price` 指令
2. 使用 Beancount 的价格获取工具(如 `bean-price`)
3. 编写脚本从汇率API自动更新

### Q3: 历史汇率如何处理?

A: 指定 `date` 参数:

```python
# 使用2024年1月5日的汇率
result = context.convert_amount(1200, "JPY", "CNY", date="2024-01-05")
```

Beancount 会自动查找该日期或之前最近的汇率。

### Q4: AI 会自动处理多币种吗?

A: 目前需要手动配置。建议:
1. 在 AI 提示词中明确说明多币种处理方式
2. 在 handler 中检测结果是否包含currency列
3. 自动调用 `convert_query_result()` 进行转换

## 总结

✅ **正确的多币种处理流程:**

```
1. 定义汇率 (price指令)
     ↓
2. BQL按币种分组查询
     ↓
3. 使用 convert_amount() 或 convert_query_result() 转换
     ↓
4. 求和得到统一货币的总额
     ↓
5. 展示结果(标注转换信息)
```

❌ **错误做法:**
- 直接 `sum(position)` 混合币种
- 忽略汇率直接相加
- 不做任何转换就展示

🎯 **关键要点:**
- 财务精准性是第一位的
- 所有汇总必须先转换为统一货币
- 明确标注汇率和转换日期
- 提供原始金额和转换后金额两个视图
