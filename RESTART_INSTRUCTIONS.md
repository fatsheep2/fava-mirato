# 🔄 重启服务器查看多币种修复

## ✅ 修复已完成

所有模板的BQL查询已经修复完成并通过测试:

```bash
$ python3 test_templates.py
🎉 所有模板都通过了检查!
```

## 🎯 你的问题

**当前显示（错误）:**
```
账户: Expenses:Shopping:Electronics:电子产品
金额: 64,800
```

**应该显示（正确）:**
```
账户                                      货币    金额
Expenses:Shopping:Electronics:电子产品    CNY     8,766.09
Expenses:Shopping:Electronics:电子产品    THB     56,000.00
```

## 🔍 原因分析

你看到的 **64,800** 是因为:
- 服务器仍在运行旧版本的代码
- 旧代码使用 `sum(position)` 直接相加不同货币
- 56,000 + 8,766 = 64,800 ❌

**新代码已修复为:**
- 使用 `sum(number) GROUP BY currency`
- 每种货币单独一行显示 ✅

## ⚡ 立即修复步骤

### 步骤 1: 停止当前服务器

在运行服务器的终端窗口按 `Ctrl+C` 停止服务器

或者运行:
```bash
pkill -f "python dev.py"
```

### 步骤 2: 重新启动服务器

```bash
python dev.py
```

### 步骤 3: 清除浏览器缓存并访问

1. 在浏览器中按 `Ctrl+Shift+R` (强制刷新)
2. 访问: http://localhost:5001/mirato/template/financial-overview
3. 滚动到 **"💳 支出分析 (最近3个月)"** 部分

## 🎉 预期结果

你应该看到 **三列** 的表格:

| 账户 | 货币 | 金额 |
|------|------|------|
| Expenses:Shopping:Electronics:电子产品 | CNY | 8766.09 |
| Expenses:Shopping:Electronics:电子产品 | THB | 56000.00 |
| Expenses:Food:午餐 | CNY | ... |
| Expenses:Food:午餐 | JPY | ... |
| ... | ... | ... |

**关键点:**
- ✅ 有 **currency** 列
- ✅ 相同账户的不同货币会显示在不同行
- ✅ 数字不会混合相加

## 🧪 验证查询已修复

你可以检查模板文件确认修复:

```bash
grep "expense_by_category" fava_mirato/data/templates/financial-overview.json -A 2
```

应该看到:
```json
"bql": "SELECT account, currency, sum(number) AS total FROM postings WHERE account ~ '^Expenses' AND date >= date_add(today(), -90) GROUP BY account, currency ORDER BY total DESC LIMIT 20"
```

**关键部分:**
- ✅ `sum(number)` (不是 sum(position))
- ✅ `FROM postings`
- ✅ `GROUP BY account, currency`

## ❓ 如果重启后仍有问题

### 检查1: 确认使用正确的端口

你的 dev.py 应该在端口 5001:
```bash
ps aux | grep "dev.py"
```

### 检查2: 检查模板是否正确加载

在浏览器开发者工具中:
1. 打开 Network 标签
2. 刷新页面
3. 查找对 `/mirato/template/financial-overview` 的请求
4. 检查响应中的查询是否包含 `GROUP BY currency`

### 检查3: 查看服务器日志

启动时添加 debug 标志:
```bash
python dev.py --debug
```

查看是否有错误信息。

## 📊 测试其他模板

所有这些模板都已修复,你也可以测试:

1. **account-balances** - 账户余额总览
   - http://localhost:5001/mirato/template/account-balances

2. **income-expenses-analysis** - 收支分析
   - http://localhost:5001/mirato/template/income-expenses-analysis

3. **asset-allocation** - 资产配置
   - http://localhost:5001/mirato/template/asset-allocation

所有模板现在都会正确显示多币种数据! ✅

## 📝 下一步（可选）

如果你想看到货币转换（例如 "56,000 THB ≈ 12,305 CNY"），需要:

1. 在 `.bean` 文件中定义汇率:
```beancount
2024-01-01 price THB 0.22 CNY
2024-01-01 price JPY 0.05 CNY
2024-01-01 price USDT 7.20 CNY
```

2. 这个功能的API已经实现 (`TemplateContext.convert_amount()`)
3. 后续可以在模板渲染时集成自动转换

---

**重要:** 立即重启服务器就能看到修复效果! 🚀
