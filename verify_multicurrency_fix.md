# 验证多币种修复

## 问题说明

**你的问题:**
- 账户 `Expenses:Shopping:Electronics` 包含:
  - 8,766.09 CNY (人民币)
  - 56,000 THB (泰铢,约12,305 CNY)
- **错误显示:** 64,800 (直接把56000和8766相加)
- **正确显示:** 应该分开显示两种货币,或转换后显示总计约21,071 CNY

## 修复内容

所有模板的BQL查询已从:
```sql
-- ❌ 错误 (混合币种)
SELECT account, sum(position) AS total
WHERE account ~ '^Expenses'
GROUP BY account
```

修复为:
```sql
-- ✅ 正确 (按币种分组)
SELECT account, currency, sum(number) AS total
FROM postings
WHERE account ~ '^Expenses'
GROUP BY account, currency
```

## 验证步骤

### 1. 重启服务器

```bash
# 停止当前服务器 (Ctrl+C)
# 重新启动
python dev.py
```

### 2. 访问模板并检查

访问: `http://localhost:5001/mirato/template/financial-overview`

滚动到 "💳 支出分析 (最近3个月)" 部分

### 3. 预期结果

**修复后应该看到:**

| 账户 | 货币 | 金额 |
|------|------|------|
| Expenses:Shopping:Electronics:电子产品 | CNY | 8766.09 |
| Expenses:Shopping:Electronics:电子产品 | THB | 56000.00 |
| ... | ... | ... |

**三列:** `account`, `currency`, `total`

### 4. 如果仍然看到两列

如果只看到:

| 账户 | 金额 |
|------|------|
| Expenses:Shopping:Electronics:电子产品 | 64800 |

说明:
- 浏览器缓存了旧页面 → 强制刷新 (Ctrl+Shift+R)
- 或者服务器未重启 → 重新启动 `python dev.py`

## 其他测试模板

你也可以测试这些模板:

1. **account-balances** - 账户余额总览
   - 应该看到每个账户按币种分行显示

2. **income-expenses-analysis** - 收支分析
   - 支出应该按币种分组

3. **asset-allocation** - 资产配置
   - 资产应该按币种显示

## 如需货币转换

如果你想看到 "56,000 THB = 12,305 CNY" 这样的转换:

### 方法1: 在.bean文件中定义汇率

```beancount
2024-01-01 price THB 0.22 CNY
2024-06-01 price THB 0.21975 CNY  ; 更新的汇率
```

### 方法2: 未来功能

我们已经实现了货币转换API,可以在后续版本中集成到模板显示中。

## 期望的最终效果

**明细表:**
```
账户                              货币    金额        (折合CNY)
----------------------------------------------------------------
Expenses:Shopping:Electronics    CNY     8,766.09    8,766.09
Expenses:Shopping:Electronics    THB     56,000.00   12,305.00
----------------------------------------------------------------
总计 (CNY):                                         21,071.09
```

目前第一阶段修复:显示明细(每种货币一行)

下一阶段:添加转换列和汇总行

## 确认修复成功

如果你看到了**三列数据**(account, currency, total),
并且 THB 和 CNY 分开显示了,

那就说明修复成功! ✅

## 仍有问题?

如果重启后仍然看到混合数据:

1. 检查模板文件内容:
   ```bash
   grep "expense_by_category" fava_mirato/data/templates/financial-overview.json -A 2
   ```

   应该看到:
   ```json
   "bql": "SELECT account, currency, sum(number) AS total FROM postings..."
   ```

2. 运行测试脚本:
   ```bash
   python3 test_templates.py
   ```

   应该显示: `🎉 所有模板都通过了检查!`

3. 如果以上都正确,请提供:
   - 浏览器控制台的错误信息
   - 网络请求的响应内容
