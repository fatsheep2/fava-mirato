# 模板示例

本页面展示了一些完整的模板示例,帮助你快速上手模板开发。

## 基础示例

### 简单支出报表

这是一个最简单的模板,展示如何查询和展示支出数据。

```json
{
  "id": "simple-expenses",
  "title": "简单支出报表",
  "description": "展示所有支出账户的汇总数据",
  "version": "1.0.0",
  "author": "Fava Mirato Team",
  "tags": ["expenses", "basic"],
  "type": "static",
  "queries": [
    {
      "name": "total_expenses",
      "bql": "SELECT account, sum(position) AS total WHERE account ~ 'Expenses' GROUP BY account ORDER BY total DESC LIMIT 10",
      "description": "获取前10大支出账户"
    },
    {
      "name": "expenses_sum",
      "bql": "SELECT sum(position) AS total WHERE account ~ 'Expenses'",
      "description": "获取总支出"
    }
  ],
  "layout": [
    {
      "type": "text",
      "content": "# 💰 支出分析报表",
      "variant": "normal"
    },
    {
      "type": "metric",
      "title": "总支出",
      "value": "{{expenses_sum.total}}",
      "helper": "所有支出账户的总和"
    },
    {
      "type": "chart",
      "chart_type": "pie",
      "query": "total_expenses",
      "x_key": "account",
      "y_key": "total",
      "options": {
        "title": "支出账户分布"
      }
    },
    {
      "type": "table",
      "query": "total_expenses",
      "columns": ["account", "total"],
      "limit": 10
    }
  ]
}
```

**特点**:
- 使用两个简单的 BQL 查询
- 包含指标、饼图和表格
- 适合初学者学习

## 进阶示例

### 年度财务概览

展示如何使用占位符和多种组件类型。

```json
{
  "id": "yearly-overview",
  "title": "年度财务概览",
  "description": "快速查看本年度的支出亮点、关键指标和趋势图",
  "author": "Mirato Team",
  "version": "1.0.0",
  "tags": ["年度", "支出", "趋势"],
  "queries": [
    {
      "name": "top_spending",
      "description": "年度最大支出账户",
      "bql": "SELECT account, sum(position) AS total WHERE account ~ 'Expenses' AND year = 2025 GROUP BY account ORDER BY total DESC LIMIT 1"
    },
    {
      "name": "annual_expenses",
      "description": "年度支出总额",
      "bql": "SELECT sum(position) AS total WHERE account ~ 'Expenses' AND year = 2025"
    },
    {
      "name": "monthly_expenses",
      "description": "月度支出趋势",
      "bql": "SELECT yearmonth(date) AS month, sum(position) AS total WHERE account ~ 'Expenses' AND year = 2025 GROUP BY month ORDER BY month"
    },
    {
      "name": "expense_breakdown",
      "description": "支出构成明细",
      "bql": "SELECT account, sum(position) AS total WHERE account ~ 'Expenses' AND year = 2025 GROUP BY account ORDER BY total DESC"
    }
  ],
  "placeholders": {
    "支出最多的账户": "top_spending.account",
    "支出金额": "top_spending.total"
  },
  "layout": [
    {
      "type": "text",
      "variant": "info",
      "content": "今年支出最多的项目是 <strong>#bql支出最多的账户</strong>,总计 #bql支出金额。"
    },
    {
      "type": "metric",
      "title": "年度支出总额",
      "value": "{{annual_expenses.total}}",
      "helper": "来自所有 Expenses 账户的合计"
    },
    {
      "type": "chart",
      "chart_type": "line",
      "query": "monthly_expenses",
      "x_key": "month",
      "y_key": "total",
      "options": {
        "title": "月度支出趋势"
      }
    },
    {
      "type": "table",
      "query": "expense_breakdown",
      "columns": ["account", "total"],
      "limit": 10
    }
  ]
}
```

**特点**:
- 使用占位符简化文本引用
- 折线图展示趋势
- 动态文本提供洞察

### 账户余额总览

展示如何处理多种账户类型。

```json
{
  "id": "account-balances",
  "title": "账户余额总览",
  "description": "显示所有账户的当前余额,按账户类型分组",
  "version": "1.0.0",
  "author": "Fava Mirato Team",
  "tags": ["balance", "accounts", "overview"],
  "type": "static",
  "queries": [
    {
      "name": "assets",
      "bql": "SELECT account, sum(position) AS balance WHERE account ~ 'Assets' GROUP BY account ORDER BY balance DESC",
      "description": "资产账户余额"
    },
    {
      "name": "liabilities",
      "bql": "SELECT account, sum(position) AS balance WHERE account ~ 'Liabilities' GROUP BY account ORDER BY balance DESC",
      "description": "负债账户余额"
    },
    {
      "name": "total_assets",
      "bql": "SELECT sum(position) AS total WHERE account ~ 'Assets'",
      "description": "总资产"
    },
    {
      "name": "total_liabilities",
      "bql": "SELECT sum(position) AS total WHERE account ~ 'Liabilities'",
      "description": "总负债"
    }
  ],
  "layout": [
    {
      "type": "text",
      "content": "# 💼 账户余额总览",
      "variant": "normal"
    },
    {
      "type": "metric",
      "title": "总资产",
      "value": "{{total_assets.total}}",
      "helper": "所有资产账户余额总和"
    },
    {
      "type": "metric",
      "title": "总负债",
      "value": "{{total_liabilities.total}}",
      "helper": "所有负债账户余额总和"
    },
    {
      "type": "text",
      "content": "## 📈 资产账户",
      "variant": "normal"
    },
    {
      "type": "table",
      "query": "assets",
      "columns": ["account", "balance"]
    },
    {
      "type": "chart",
      "chart_type": "bar",
      "query": "assets",
      "x_key": "account",
      "y_key": "balance",
      "options": {
        "title": "资产分布"
      }
    },
    {
      "type": "text",
      "content": "## 📉 负债账户",
      "variant": "normal"
    },
    {
      "type": "table",
      "query": "liabilities",
      "columns": ["account", "balance"]
    }
  ]
}
```

**特点**:
- 多个并列的查询和组件
- 使用小标题分隔不同部分
- 柱状图对比资产

## 高级示例

### 月度现金流分析

综合运用多种技术的复杂模板。

```json
{
  "id": "monthly-cashflow",
  "title": "月度现金流分析",
  "description": "分析当月的收入、支出和现金流变化",
  "version": "1.0.0",
  "author": "Advanced User",
  "tags": ["cashflow", "monthly", "income", "expenses"],
  "queries": [
    {
      "name": "income",
      "bql": "SELECT sum(position) AS total WHERE account ~ 'Income' AND month(date) = month(today())"
    },
    {
      "name": "expenses",
      "bql": "SELECT sum(position) AS total WHERE account ~ 'Expenses' AND month(date) = month(today())"
    },
    {
      "name": "income_breakdown",
      "bql": "SELECT account, sum(position) AS amount WHERE account ~ 'Income' AND month(date) = month(today()) GROUP BY account"
    },
    {
      "name": "expense_breakdown",
      "bql": "SELECT account, sum(position) AS amount WHERE account ~ 'Expenses' AND month(date) = month(today()) GROUP BY account ORDER BY amount DESC"
    },
    {
      "name": "daily_expenses",
      "bql": "SELECT day(date) AS day, sum(position) AS total WHERE account ~ 'Expenses' AND month(date) = month(today()) GROUP BY day ORDER BY day"
    }
  ],
  "placeholders": {
    "收入": "income.total",
    "支出": "expenses.total"
  },
  "layout": [
    {
      "type": "text",
      "content": "# 💸 月度现金流分析",
      "variant": "normal"
    },
    {
      "type": "alert",
      "variant": "info",
      "content": "本报表统计当前自然月的现金流数据"
    },
    {
      "type": "text",
      "variant": "normal",
      "content": "本月收入 #bql收入,支出 #bql支出"
    },
    {
      "type": "metric",
      "title": "月度收入",
      "value": "{{income.total}}",
      "helper": "当月所有收入"
    },
    {
      "type": "metric",
      "title": "月度支出",
      "value": "{{expenses.total}}",
      "helper": "当月所有支出"
    },
    {
      "type": "text",
      "content": "## 📅 每日支出趋势",
      "variant": "normal"
    },
    {
      "type": "chart",
      "chart_type": "line",
      "query": "daily_expenses",
      "x_key": "day",
      "y_key": "total",
      "options": {
        "title": "每日支出金额"
      }
    },
    {
      "type": "text",
      "content": "## 💰 收入明细",
      "variant": "normal"
    },
    {
      "type": "chart",
      "chart_type": "pie",
      "query": "income_breakdown",
      "x_key": "account",
      "y_key": "amount",
      "options": {
        "title": "收入来源分布"
      }
    },
    {
      "type": "table",
      "query": "income_breakdown",
      "columns": ["account", "amount"]
    },
    {
      "type": "text",
      "content": "## 💳 支出明细",
      "variant": "normal"
    },
    {
      "type": "chart",
      "chart_type": "bar",
      "query": "expense_breakdown",
      "x_key": "account",
      "y_key": "amount",
      "options": {
        "title": "支出类别排行"
      }
    },
    {
      "type": "table",
      "query": "expense_breakdown",
      "columns": ["account", "amount"],
      "limit": 20
    }
  ]
}
```

**特点**:
- 使用当前时间相关的 BQL 函数
- 多层次的数据展示
- 综合运用所有组件类型

## BQL 查询技巧

### 常用过滤条件

```sql
-- 按账户类型过滤
WHERE account ~ 'Assets'
WHERE account ~ 'Expenses'

-- 按时间过滤
WHERE year = 2025
WHERE month(date) = 1
WHERE yearmonth(date) = '2025-01'

-- 组合条件
WHERE account ~ 'Expenses' AND year = 2025
```

### 聚合和分组

```sql
-- 求和
SELECT sum(position) AS total

-- 按账户分组
GROUP BY account

-- 按时间分组
GROUP BY yearmonth(date)
GROUP BY year
```

### 排序和限制

```sql
-- 降序排列
ORDER BY total DESC

-- 限制结果数量
LIMIT 10

-- 组合使用
ORDER BY date DESC LIMIT 20
```

## 设计模式

### 仪表板模式

顶部显示关键指标,下方展示详细数据:

```
1. 标题
2. 关键指标 x 3
3. 趋势图表
4. 详细表格
```

### 对比分析模式

并排展示两类数据进行对比:

```
1. 标题
2. A 类指标 | B 类指标
3. A 类图表 | B 类图表
4. A 类表格 | B 类表格
```

### 时间序列模式

强调数据随时间的变化:

```
1. 标题
2. 总体指标
3. 时间序列图表 (折线图)
4. 周期对比表格
```

## 常见问题模板

### 查询返回空结果

```json
{
  "type": "alert",
  "variant": "warning",
  "content": "暂无数据。请检查你的账本中是否有相关交易记录。"
}
```

### 多货币账本

使用 `convert()` 函数统一货币:

```sql
SELECT account, sum(convert(position, 'USD')) AS balance
WHERE account ~ 'Assets'
GROUP BY account
```

## 下一步

- [模板开发指南](../guide/template-development.md) - 深入学习模板开发
- [组件 API 参考](../api/components.md) - 查看完整的组件文档
