# Fava Mirato 使用指南

## 快速开始

### 1. 安装

```bash
pip install fava-mirato
```

如果需要 AI 功能：

```bash
pip install fava-mirato[ollama]
```

### 2. 配置

**方式 1：使用 .fava/config.py（推荐）**

在你的 beancount 文件所在目录创建 `.fava/config.py`：

```python
plugins = [
    "fava_mirato",
]
```

**方式 2：在 beancount 文件中配置**

在你的 beancount 文件中添加：

```beancount
2010-01-01 custom "fava-extension" "fava_mirato"
```

**重要**：不要使用 `option "plugin"`，这会导致错误！

### 3. 启动 Fava

```bash
fava your-beancount-file.beancount
```

在浏览器中打开 Fava，你应该能在侧边栏看到 "Mirato" 菜单项。

## 功能使用

### BQL 查询编辑器

1. 点击 "Mirato" 菜单进入插件界面
2. 在左侧的查询编辑器中输入 BQL 查询
3. 点击 "执行查询" 按钮或按 `Ctrl+Enter` 执行查询
4. 查看右侧的查询结果

**示例查询：**

```sql
-- 查询所有支出账户的余额
SELECT account, sum(number) as balance
WHERE account ~ 'Expenses'
GROUP BY account
ORDER BY balance DESC
```

```sql
-- 按月统计支出
SELECT 
  year(date) as year,
  month(date) as month,
  sum(number) as total
WHERE account ~ 'Expenses'
GROUP BY year, month
ORDER BY year DESC, month DESC
```

### 模板市场

现已支持标准化模板 DSL：访问 `/mirato/templates` 查看所有模板，或直接打开 `/mirato/templates/<template_id>` 获取详细报表页面。

- 模板文件描述页面布局、可视化组件、命名查询及占位符
- Mirato 会执行模板声明的 BQL，自动将结果填充到文本、图表、表格
- 你可以将模板存放在 `fava_mirato/templates/marketplace/` 或远程仓库，支持热重载

**配置模板源：**

在配置文件中设置：

```python
FAVA_MIRATO_TEMPLATE_REPO = "https://github.com/yourusername/fava-mirato-templates"
```

**访问方式：**

```text
/mirato/templates           # 模板列表
/mirato/templates/<template_id>  # 模板详情
```

### 账户信息

在左侧面板的 "账户信息" 部分：
- 查看所有账户列表
- 点击账户名称可快速插入到查询编辑器中

### 图表展示

执行查询后：
1. 在 "查询结果" 面板中选择图表类型（折线图、柱状图、饼图等）
2. 图表会自动渲染
3. 可以同时显示表格和图表

### AI 辅助功能（需要 Ollama）

#### 安装和配置 Ollama

1. 安装 Ollama：访问 https://ollama.ai 下载并安装
2. 启动 Ollama 服务（通常会自动启动）
3. 下载模型：

```bash
ollama pull llama2
# 或其他模型，如：
# ollama pull mistral
# ollama pull codellama
```

4. 在 Fava 配置中设置：

```python
FAVA_MIRATO_OLLAMA_URL = "http://localhost:11434"
FAVA_MIRATO_OLLAMA_MODEL = "llama2"
```

#### 使用 AI 功能

1. **AI 优化查询**：点击 "🤖 AI 优化" 按钮，AI 会分析你的查询并提供优化建议

2. **AI 建议图表类型**：点击 "🤖 建议" 按钮，AI 会根据数据特征建议最合适的图表类型

3. **AI 生成报表描述**：点击 "🤖 描述" 按钮，AI 会分析数据并生成报表描述和洞察

## 创建自定义模板

模板是 YAML 格式的文件，包含以下字段：

```yaml
name: 模板名称
description: 模板描述
category: 分类
bql: |
  SELECT account, sum(number)
  WHERE account ~ '{{account_pattern}}'
  GROUP BY account
variables:
  account_pattern:
    type: string
    description: 账户模式
    default: "Expenses"
```

### 模板变量

模板支持变量替换，使用 `{{variable_name}}` 格式：

- `{{account_names}}` - 所有账户名称列表
- `{{accounts}}` - 账户对象列表
- `{{commodities}}` - 商品/货币列表

### 发布模板

1. 创建 GitHub 仓库存放模板
2. 在仓库中创建 `templates/` 目录
3. 将模板文件放入该目录
4. 在配置中设置仓库 URL：

```python
FAVA_MIRATO_TEMPLATE_REPO = "https://github.com/yourusername/your-templates-repo"
```

## 常见问题

### Q: 模板加载失败？

A: 检查：
1. 模板仓库 URL 是否正确
2. 网络连接是否正常
3. 模板文件路径是否正确

### Q: Ollama 功能不可用？

A: 检查：
1. Ollama 服务是否运行：`ollama list`
2. 配置的 URL 和模型名称是否正确
3. 防火墙是否阻止了连接

### Q: 查询执行失败？

A: 检查：
1. BQL 语法是否正确
2. 账户名称是否存在
3. 查看错误信息提示

## 高级用法

### 自定义 API 端点

如果需要自定义 API 行为，可以扩展 `fava_mirato/api.py` 中的路由。

### 扩展模板管理器

可以继承 `TemplateManager` 类来支持其他模板源（如 GitLab、本地文件系统等）。

### 自定义图表配置

在 `mirato.js` 中可以扩展图表配置，支持更多 ECharts 选项。

## 贡献

欢迎提交 Issue 和 Pull Request！

