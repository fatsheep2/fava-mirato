# 组件 API 参考

本文档详细说明了 Fava Mirato 模板系统中所有可用的组件类型及其配置选项。

## 组件通用属性

所有组件都有以下属性:

- **type**: (必需) 组件类型,如 `text`, `metric`, `table`, `chart`

## 文本组件 (Text)

显示文本内容,支持 Markdown 和 HTML。

### 属性

| 属性 | 类型 | 必需 | 默认值 | 说明 |
|------|------|------|--------|------|
| type | string | ✓ | - | 固定为 `"text"` |
| content | string | ✓ | - | 文本内容,支持 Markdown 和占位符 |
| variant | string | ✗ | `"normal"` | 文本样式变体 |

### variant 选项

- `normal`: 普通样式
- `muted`: 浅灰色文本
- `info`: 蓝色信息文本
- `warning`: 黄色警告文本

### 示例

```json
{
  "type": "text",
  "content": "# 财务报表\n\n这是一个**重要**的报表。",
  "variant": "normal"
}
```

### 动态文本

使用占位符语法引用查询结果:

```json
{
  "type": "text",
  "variant": "info",
  "content": "本月最大支出: <strong>#bql最大支出账户</strong>"
}
```

## 指标组件 (Metric)

显示单个关键指标,通常是汇总数据。

### 属性

| 属性 | 类型 | 必需 | 默认值 | 说明 |
|------|------|------|--------|------|
| type | string | ✓ | - | 固定为 `"metric"` |
| title | string | ✓ | - | 指标标题 |
| value | string | ✓ | - | 指标值,使用 `{{query.field}}` 语法 |
| helper | string | ✗ | - | 辅助说明文本 |

### 示例

```json
{
  "type": "metric",
  "title": "总资产",
  "value": "{{total_assets.balance}}",
  "helper": "所有资产账户的余额总和"
}
```

### 值引用语法

使用双花括号语法引用查询结果:

```
{{query_name.field_name}}
```

- `query_name`: queries 数组中定义的查询名称
- `field_name`: 查询结果中的字段名

## 表格组件 (Table)

以表格形式展示查询结果。

### 属性

| 属性 | 类型 | 必需 | 默认值 | 说明 |
|------|------|------|--------|------|
| type | string | ✓ | - | 固定为 `"table"` |
| query | string | ✓ | - | 引用的查询名称 |
| columns | array | ✓ | - | 要显示的列名数组 |
| limit | number | ✗ | 无限制 | 限制显示的行数 |

### 示例

```json
{
  "type": "table",
  "query": "expense_breakdown",
  "columns": ["account", "amount", "percentage"],
  "limit": 20
}
```

### 列名说明

- `columns` 数组中的值必须匹配查询结果中的字段名
- 列按数组顺序显示
- 字段名会作为表头显示

## 图表组件 (Chart)

使用 ECharts 展示可视化图表。

### 属性

| 属性 | 类型 | 必需 | 默认值 | 说明 |
|------|------|------|--------|------|
| type | string | ✓ | - | 固定为 `"chart"` |
| chart_type | string | ✓ | - | 图表类型 |
| query | string | ✓ | - | 数据源查询名称 |
| x_key | string | ✓ | - | X 轴数据字段名 |
| y_key | string | ✓ | - | Y 轴数据字段名(数值) |
| options | object | ✗ | `{}` | ECharts 额外配置 |

### chart_type 选项

- `line`: 折线图
- `bar`: 柱状图
- `pie`: 饼图

### 折线图示例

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

### 柱状图示例

```json
{
  "type": "chart",
  "chart_type": "bar",
  "query": "category_totals",
  "x_key": "category",
  "y_key": "amount",
  "options": {
    "title": "支出类别对比"
  }
}
```

### 饼图示例

```json
{
  "type": "chart",
  "chart_type": "pie",
  "query": "expense_distribution",
  "x_key": "account",
  "y_key": "percentage",
  "options": {
    "title": "支出分布"
  }
}
```

### options 配置

`options` 对象目前支持:

- `title`: 图表标题

未来可能支持更多 ECharts 原生配置选项。

## 警告组件 (Alert)

显示提示、警告或错误信息。

### 属性

| 属性 | 类型 | 必需 | 默认值 | 说明 |
|------|------|------|--------|------|
| type | string | ✓ | - | 固定为 `"alert"` |
| content | string | ✓ | - | 警告内容 |
| variant | string | ✗ | `"info"` | 警告类型 |

### variant 选项

- `info`: 蓝色信息提示
- `warning`: 黄色警告
- `error`: 红色错误
- `success`: 绿色成功

### 示例

```json
{
  "type": "alert",
  "variant": "warning",
  "content": "本报表数据截至昨日,今日数据尚未更新。"
}
```

## 代码块组件 (Code Block)

显示代码片段或原始文本。

### 属性

| 属性 | 类型 | 必需 | 默认值 | 说明 |
|------|------|------|--------|------|
| type | string | ✓ | - | 固定为 `"code_block"` |
| content | string | ✓ | - | 代码内容 |
| language | string | ✗ | `"text"` | 代码语言 |
| label | string | ✗ | - | 代码块标签 |

### 示例

```json
{
  "type": "code_block",
  "language": "sql",
  "label": "查询语句",
  "content": "SELECT account, sum(position) FROM entries GROUP BY account"
}
```

## 占位符系统

### {{}} 语法

用于引用查询结果的特定字段:

```
{{query_name.field_name}}
```

示例:
```json
{
  "type": "metric",
  "value": "{{total_assets.balance}}"
}
```

### #bql 语法

用于文本中的动态内容替换,需要配合 `placeholders` 定义:

```json
{
  "placeholders": {
    "最大支出": "top_expense.account",
    "金额": "top_expense.total"
  }
}
```

在文本中使用:
```
本月最大支出是 #bql最大支出,金额 #bql金额
```

### 占位符解析顺序

1. 首先解析 `{{}}` 语法
2. 然后解析 `#bql` 语法
3. 如果查询无结果,占位符被替换为空字符串

## 数据格式化

### 货币金额

查询结果中的 Position 对象会自动格式化为可读格式:

- 输入: `{'USD': Decimal('100.50')}`
- 输出: `100.50 USD`

### 多货币

如果查询返回多货币金额:

- 输入: `{'USD': Decimal('100'), 'EUR': Decimal('50')}`
- 输出: `100 USD, 50 EUR`

### 日期格式

日期字段保持 Beancount 原始格式:

- `2025-01-15`
- `2025-01` (yearmonth)
- `2025` (year)

## 完整组件示例

### 综合报表示例

```json
{
  "id": "comprehensive-report",
  "title": "综合财务报表",
  "queries": [
    {
      "name": "summary",
      "bql": "SELECT sum(position) AS total WHERE account ~ 'Assets'"
    },
    {
      "name": "details",
      "bql": "SELECT account, sum(position) AS balance WHERE account ~ 'Assets' GROUP BY account"
    },
    {
      "name": "trend",
      "bql": "SELECT month(date) AS month, sum(position) AS total WHERE account ~ 'Assets' GROUP BY month"
    }
  ],
  "layout": [
    {
      "type": "text",
      "content": "# 📊 综合财务报表",
      "variant": "normal"
    },
    {
      "type": "alert",
      "variant": "info",
      "content": "数据更新时间: 2025-01-15"
    },
    {
      "type": "metric",
      "title": "总资产",
      "value": "{{summary.total}}",
      "helper": "所有资产账户余额"
    },
    {
      "type": "chart",
      "chart_type": "line",
      "query": "trend",
      "x_key": "month",
      "y_key": "total",
      "options": {
        "title": "资产趋势"
      }
    },
    {
      "type": "table",
      "query": "details",
      "columns": ["account", "balance"],
      "limit": 10
    }
  ]
}
```

## 最佳实践

### 组件顺序

推荐的组件排列顺序:

1. 标题(文本组件)
2. 提示信息(警告组件)
3. 关键指标(指标组件)
4. 可视化图表(图表组件)
5. 详细数据(表格组件)

### 性能优化

- 使用 `limit` 限制表格行数
- 避免在单个模板中使用过多图表
- 合理使用查询,避免重复查询相同数据

### 可访问性

- 为图表添加有意义的 title
- 表格列名使用清晰的命名
- 提供适当的辅助说明文本

## 下一步

- [模板开发指南](../guide/template-development.md) - 学习如何组合这些组件
- [示例模板](../examples/templates.md) - 查看实际模板示例
