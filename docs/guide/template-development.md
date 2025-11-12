# 模板开发指南

本指南将教你如何创建自己的 Fava Mirato 模板。

## 模板结构

一个模板是一个 JSON 文件,包含以下部分:

```json
{
  "id": "template-id",
  "title": "模板标题",
  "description": "模板描述",
  "version": "1.0.0",
  "author": "作者名",
  "tags": ["标签1", "标签2"],
  "type": "static",
  "queries": [...],
  "placeholders": {...},
  "layout": [...]
}
```

## 元数据字段

### 必需字段

- **id**: 模板唯一标识符,使用小写字母、数字、短横线,如 `monthly-expenses`
- **title**: 模板显示名称
- **description**: 简短描述模板功能
- **version**: 版本号,遵循语义化版本
- **queries**: BQL 查询数组
- **layout**: 组件布局数组

### 可选字段

- **author**: 作者名称
- **tags**: 标签数组,用于分类和搜索
- **type**: 模板类型,目前支持 `static`
- **placeholders**: 占位符映射,用于简化引用

## 定义查询

### 基本查询

```json
{
  "queries": [
    {
      "name": "total_expenses",
      "description": "总支出查询",
      "bql": "SELECT sum(position) AS total WHERE account ~ 'Expenses'"
    }
  ]
}
```

### 查询字段说明

- **name**: 查询名称,在 layout 中引用
- **bql**: Beancount 查询语言语句
- **description**: 查询说明(可选)

### BQL 查询示例

#### 按账户分组汇总

```sql
SELECT account, sum(position) AS total
WHERE account ~ 'Expenses'
GROUP BY account
ORDER BY total DESC
LIMIT 10
```

#### 时间范围过滤

```sql
SELECT sum(position) AS total
WHERE account ~ 'Expenses'
AND year = 2025
```

#### 月度趋势

```sql
SELECT yearmonth(date) AS month, sum(position) AS total
WHERE account ~ 'Expenses'
AND year = 2025
GROUP BY month
ORDER BY month
```

#### 货币转换

```sql
SELECT account, sum(convert(position, 'USD')) AS balance
WHERE account ~ 'Assets'
GROUP BY account
```

## 使用占位符

占位符让你可以用简短的别名引用查询结果。

### 定义占位符

```json
{
  "placeholders": {
    "最大支出账户": "top_spending.account",
    "支出金额": "top_spending.total"
  }
}
```

### 在文本中使用

```json
{
  "type": "text",
  "content": "本月支出最多的是 #bql最大支出账户,金额为 #bql支出金额"
}
```

### 占位符语法

- 使用 `#bql` 前缀
- 后跟占位符名称(支持中文、字母、数字、下划线)
- 系统会自动替换为对应的查询结果

## 布局组件

### 文本组件

显示标题、段落等文本内容。

```json
{
  "type": "text",
  "content": "# 📊 月度支出报表",
  "variant": "normal"
}
```

**variant 选项**:
- `normal`: 普通文本
- `muted`: 灰色文本
- `info`: 蓝色提示文本
- `warning`: 黄色警告文本

**支持 Markdown**:
- 标题: `# 标题`
- 加粗: `**粗体**`
- 链接: `[链接](url)`
- HTML: `<strong>内容</strong>`

### 指标组件

显示关键数值指标。

```json
{
  "type": "metric",
  "title": "总支出",
  "value": "{{expenses_sum.total}}",
  "helper": "本年度所有支出账户的总和"
}
```

**字段说明**:
- `title`: 指标标题
- `value`: 使用 `{{query_name.field}}` 语法引用查询结果
- `helper`: 辅助说明(可选)

### 表格组件

以表格形式展示查询结果。

```json
{
  "type": "table",
  "query": "expense_breakdown",
  "columns": ["account", "total"],
  "limit": 10
}
```

**字段说明**:
- `query`: 引用的查询名称
- `columns`: 要显示的列名数组
- `limit`: 限制显示行数(可选)

### 图表组件

使用 ECharts 展示可视化图表。

#### 饼图示例

```json
{
  "type": "chart",
  "chart_type": "pie",
  "query": "category_breakdown",
  "x_key": "category",
  "y_key": "amount",
  "options": {
    "title": "支出类别分布"
  }
}
```

#### 折线图示例

```json
{
  "type": "chart",
  "chart_type": "line",
  "query": "monthly_trend",
  "x_key": "month",
  "y_key": "total",
  "options": {
    "title": "月度支出趋势"
  }
}
```

#### 柱状图示例

```json
{
  "type": "chart",
  "chart_type": "bar",
  "query": "top_accounts",
  "x_key": "account",
  "y_key": "balance",
  "options": {
    "title": "账户余额排行"
  }
}
```

**字段说明**:
- `chart_type`: 图表类型 (`pie`, `line`, `bar`)
- `query`: 数据源查询名称
- `x_key`: X 轴字段名
- `y_key`: Y 轴字段名(数值)
- `options`: ECharts 配置选项

## 完整示例

### 简单支出报表

```json
{
  "id": "simple-expenses",
  "title": "简单支出报表",
  "description": "展示支出账户的汇总数据",
  "version": "1.0.0",
  "author": "Your Name",
  "tags": ["expenses", "basic"],
  "type": "static",
  "queries": [
    {
      "name": "total_expenses",
      "bql": "SELECT account, sum(position) AS total WHERE account ~ 'Expenses' GROUP BY account ORDER BY total DESC LIMIT 10"
    },
    {
      "name": "expenses_sum",
      "bql": "SELECT sum(position) AS total WHERE account ~ 'Expenses'"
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

## 最佳实践

### 查询优化

1. **使用合适的限制**: 避免返回过多数据
2. **添加适当的索引**: 使用 `ORDER BY` 和 `LIMIT`
3. **避免复杂的嵌套查询**: 保持查询简洁

### 模板设计

1. **清晰的层次结构**: 使用标题分隔不同部分
2. **合理的组件顺序**: 先显示关键指标,再展示详细数据
3. **适当的可视化**: 选择最能表达数据特点的图表类型

### 数据验证

1. **处理空结果**: 查询可能返回空数据
2. **字段名匹配**: 确保 layout 中引用的字段存在于查询结果
3. **数据类型**: 图表的 y_key 必须是数值类型

### 版本控制

1. **语义化版本**: `主版本.次版本.修订号`
2. **向后兼容**: 尽量保持 API 兼容
3. **文档更新**: 版本变更时更新 description

## 测试模板

### 本地测试

1. 将模板文件放入 `~/.fava-mirato/templates/`
2. 重启 Fava 或刷新页面
3. 在模板市场中找到并打开模板

### 调试技巧

1. **查看浏览器控制台**: 检查 JavaScript 错误
2. **检查查询结果**: 在 Fava 的查询页面测试 BQL
3. **验证 JSON 格式**: 使用 JSON 验证器检查语法

## 分享模板

### 提交到模板仓库

1. Fork 模板仓库
2. 添加你的模板到合适的目录
3. 提交 Pull Request

### 模板命名规范

- 文件名使用小写和短横线: `monthly-expenses.json`
- ID 与文件名一致
- 使用有意义的名称,避免缩写

## 高级技巧

### 动态文本替换

结合占位符和文本组件,创建动态报表:

```json
{
  "placeholders": {
    "最大支出": "top_expense.account",
    "金额": "top_expense.total"
  },
  "layout": [
    {
      "type": "text",
      "variant": "info",
      "content": "本月最大支出项是 <strong>#bql最大支出</strong>,金额 #bql金额"
    }
  ]
}
```

### 组合多个图表

在一个模板中展示多维度数据:

```json
{
  "layout": [
    {
      "type": "chart",
      "chart_type": "line",
      "query": "trend",
      "...": "..."
    },
    {
      "type": "chart",
      "chart_type": "pie",
      "query": "breakdown",
      "...": "..."
    }
  ]
}
```

## 下一步

- [组件 API 参考](../api/components.md) - 所有组件的详细文档
- [示例模板](../examples/templates.md) - 更多模板示例
