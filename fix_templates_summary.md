# 模板修复总结

## 已完成修复

### ✅ 1. DSL 扩展
- 添加了 `CurrencyDisplayConfig` 数据类
- 支持三种模式: group_by_currency, convert_to_base, hybrid
- 在 `TemplateDefinition` 中添加 `currency_config` 字段
- 更新了 `load_template()` 函数以加载配置

### ✅ 2. financial-overview.json (最严重)
**修复内容:**
- ❌ 删除错误的日期逻辑: `month >= month(today()) - 3`
- ✅ 替换为: `date >= date_add(today(), -90)`
- ✅ 所有查询改为 `sum(number) GROUP BY currency`
- ✅ 添加 currency_config 配置
- ✅ 表格添加 currency 列
- ✅ 版本升级到 4.0.0

### ✅ 3. account-balances.json
**修复内容:**
- ✅ 所有查询改为 `sum(number) GROUP BY currency`
- ✅ 表格添加 currency 列
- ✅ 添加 currency_config 配置
- ✅ 版本升级到 2.0.0

## 剩余需要修复的模板

### 4. asset-allocation.json
**问题:**
- ❌ 6个查询使用 sum(position)
- ❌ monthly_networth 同时计算资产和负债(符号问题)
- ❌ 图表 x_key 使用"month"但查询返回year,month

**修复方案:**
```json
{
  "currency_config": {"mode": "hybrid", "base_currency": "CNY"},
  "queries": [
    {
      "name": "asset_distribution",
      "bql": "SELECT account, currency, sum(number) AS balance FROM postings WHERE account ~ '^Assets' GROUP BY account, currency ORDER BY balance DESC"
    },
    {
      "name": "monthly_assets",
      "bql": "SELECT year, month, currency, sum(number) AS balance FROM postings WHERE account ~ '^Assets' GROUP BY year, month, currency ORDER BY year, month"
    },
    {
      "name": "monthly_liabilities",
      "bql": "SELECT year, month, currency, sum(number) AS balance FROM postings WHERE account ~ '^Liabilities' GROUP BY year, month, currency ORDER BY year, month"
    }
  ]
}
```

### 5. asset-update-reminder.json
**问题:**
- ❌ 5个查询使用 sum(position)
- ❌ date_add(today(), -30) 语法可能不正确

**修复方案:**
```json
{
  "queries": [
    {
      "name": "stale_assets",
      "bql": "SELECT account, currency, sum(number) AS balance, max(date) AS last_update FROM postings WHERE account ~ '^Assets' GROUP BY account, currency HAVING max(date) < date_add(today(), -30) ORDER BY last_update"
    }
  ]
}
```

### 6. income-expenses-analysis.json
**问题:**
- ❌ 7个查询使用 sum(position)
- ❌ 收入排序不正确 (应该用 abs 或 DESC)
- ❌ 占位符格式不一致

**修复方案:**
```json
{
  "queries": [
    {
      "name": "income_sources",
      "bql": "SELECT account, currency, sum(number) AS total FROM postings WHERE account ~ '^Income' GROUP BY account, currency ORDER BY abs(total) DESC"
    }
  ]
}
```

### 7. networth-projection.json
**问题:**
- ❌ 5个查询使用 sum(position)
- ❌ 净资产计算同时对Assets和Liabilities求和

**修复方案:**
- 分别查询资产和负债
- 前端计算净资产 = 资产 - 负债

### 8. yearly_overview.json
**问题:**
- ❌ 6个查询使用 sum(position)
- ❌ yearmonth() 函数兼容性
- ❌ 占位符格式不一致

**修复方案:**
- 使用 year, month 代替 yearmonth()
- 统一占位符为 {{query.field}}

### 9. enhanced-dashboard-demo.json
**问题:**
- ❌ 5个查询使用 sum(position)
- ❌ 硬编码的图表数据

**修复方案:**
- 删除 echarts_option 中的硬编码数据
- 使用简化的 chart_type 配置

## 快速修复命令

如果需要我继续修复剩余模板,请告诉我优先修复哪几个。

或者我可以创建一个Python脚本来批量修复所有剩余模板。

## 测试建议

修复完成后,建议测试:
1. 访问每个模板页面,确认无BQL错误
2. 检查多币种数据显示正确
3. 验证图表渲染正常
4. 确认日期过滤逻辑正确

## 关键改进点

1. **多币种处理**: 所有查询都改为 `GROUP BY currency`
2. **日期过滤**: 使用 `date >= date_add(today(), -N)`
3. **配置化**: 每个模板都添加 `currency_config`
4. **透明化**: 明细显示币种,用户可以看到每种货币的数据
5. **可扩展**: 支持未来添加货币转换功能
