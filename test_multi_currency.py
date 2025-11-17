#!/usr/bin/env python3
"""测试多币种处理 - 演示问题和解决方案"""

from beancount import loader
from beancount.core import convert, prices, amount
from decimal import Decimal
import os

# 加载测试账本
entries, errors, options = loader.load_file('multi_currency_demo.bean')

# 检查是否有错误
if errors:
    print("加载账本时出现错误:")
    for error in errors:
        print(f"  {error}")
    print()

print("=" * 70)
print("多币种问题演示")
print("=" * 70)

# 问题1: 直接遍历postings会得到不同币种
print("\n【问题】不同币种无法直接相加:")
print("-" * 70)
print("账户 Expenses:Meal:午餐 包含多种货币:")

from beancount.core.data import Transaction
currencies_found = set()
for entry in entries:
    if isinstance(entry, Transaction):
        for posting in entry.postings:
            if posting.account == 'Expenses:Meal:午餐' and posting.units:
                currencies_found.add(posting.units.currency)

print(f"  发现的货币: {', '.join(sorted(currencies_found))}")
print("❌ 问题: 无法直接对不同货币求和!")
print("   1200 JPY + 35 CNY + 250 THB + 10 USDT = ???")

# 解决方案1: 使用convert函数转换为统一货币
print("\n" + "=" * 70)
print("【解决方案1】使用 convert() 函数转换为统一货币")
print("=" * 70)

# 构建价格映射
price_map = prices.build_price_map(entries)
print(f"\n价格映射已构建,包含 {len(price_map)} 个汇率对")

# 手动遍历所有postings并转换为CNY
from beancount.core.data import Transaction, TxnPosting
from datetime import date

target_currency = 'CNY'
converted_amounts = []

for entry in entries:
    if isinstance(entry, Transaction):
        for posting in entry.postings:
            if posting.account == 'Expenses:Meal:午餐':
                if posting.units:
                    # 转换为目标货币
                    converted = convert.convert_amount(
                        posting.units,
                        target_currency,
                        price_map,
                        date=entry.date
                    )
                    converted_amounts.append((entry.date, posting.units, converted))

print(f"\n找到 {len(converted_amounts)} 笔午餐支出:")
print("-" * 70)
print(f"{'日期':<12} {'原始金额':<20} {'转换为CNY':<20}")
print("-" * 70)

total_cny = Decimal('0')
for trans_date, original, converted in converted_amounts:
    print(f"{trans_date} {str(original):<20} {str(converted):<20}")
    if converted.currency == target_currency:
        total_cny += converted.number

print("-" * 70)
print(f"✅ 总计 (CNY): {total_cny:.2f}")

# 解决方案2: 使用BQL的convert函数
print("\n" + "=" * 70)
print("【解决方案2】在BQL中使用 convert() 函数 (如果支持)")
print("=" * 70)

# 注意: 标准BQL可能不直接支持convert,需要在Python层处理
print("提示: Beancount Query Language 不直接支持 convert() 函数")
print("建议: 在API层面进行货币转换处理")

# 解决方案3: 按币种分组后再转换
print("\n" + "=" * 70)
print("【解决方案3】按币种分组统计,然后转换")
print("=" * 70)

# 手动按币种分组
from collections import defaultdict
currency_totals = defaultdict(Decimal)

for entry in entries:
    if isinstance(entry, Transaction):
        for posting in entry.postings:
            if posting.account == 'Expenses:Meal:午餐' and posting.units:
                currency_totals[posting.units.currency] += posting.units.number

print("\n各币种汇总:")
print("-" * 70)
print(f"{'币种':<10} {'原始金额':<15} {'转换为CNY':<15}")
print("-" * 70)

total_in_cny = Decimal('0')
from datetime import date
latest_date = date(2024, 3, 15)  # 使用最新的日期

for currency, total in sorted(currency_totals.items()):
    # 转换为CNY
    amt = amount.Amount(total, currency)
    converted = convert.convert_amount(
        amt,
        target_currency,
        price_map,
        date=latest_date
    )

    print(f"{currency:<10} {total:>12.2f}    {converted.number:>12.2f}")

    if converted.currency == target_currency:
        total_in_cny += converted.number

print("-" * 70)
print(f"✅ 总计 (CNY): {total_in_cny:.2f}")

print("\n" + "=" * 70)
print("总结")
print("=" * 70)
print("""
多币种处理的核心要点:

1. ❌ 错误做法: 直接 sum(position) 会得到混合币种的字典,无法直接求和

2. ✅ 正确做法:
   - 方法A: 在Python层使用 convert.convert_amount() 逐笔转换
   - 方法B: 先按币种分组求和,再统一转换为目标货币
   - 方法C: 在查询时就指定使用某个日期的汇率

3. 关键API:
   - prices.build_price_map(entries)  # 构建价格映射
   - convert.convert_amount(amt, target, price_map, date)  # 转换金额

4. 汇率定义:
   - 在.bean文件中使用 Price 指令定义汇率
   - 格式: YYYY-MM-DD price CURRENCY AMOUNT TARGET_CURRENCY

5. 建议:
   - 在模板API层提供货币转换功能
   - AI生成查询时考虑多币种情况
   - 提供"按目标货币统计"的选项
""")
