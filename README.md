# Fava Mirato

一个 Fava 插件，提供**模板市场**和**标准化报表页面**功能。

## 核心理念

Fava Mirato 是一个**模板市场平台**，让用户可以：
- 浏览和下载各种标准化报表模板
- 每个模板都是独立的页面，提供特定类型的财务分析
- 模板使用标准化的 DSL 定义，确保一致性和可复用性
- 支持从 GitHub 等远程仓库同步模板

## 功能特性

### 1. 模板市场
- 📦 **模板浏览**：在 Fava 界面中浏览所有可用模板
- 🔍 **模板分类**：按标签、作者、版本等分类浏览
- 📥 **一键安装**：从远程仓库下载并安装模板
- 🔄 **自动更新**：支持模板版本管理和更新

### 2. 标准化模板系统
- 📋 **DSL 定义**：使用 JSON 格式定义模板（页面布局、BQL 查询、可视化组件）
- 🎨 **组件化**：支持文本、指标、图表、表格等多种组件
- 🔗 **数据绑定**：模板中的 BQL 查询自动执行，结果自动填充到组件中
- 📊 **ECharts 集成**：支持丰富的图表可视化

### 3. 模板类型

#### 静态报表模板（纯 BQL）
- 📈 **年度财务概览**：预定义 BQL 查询，自动生成年度报表
- 📊 **月度支出分析**：按月份和类别展示支出趋势
- 💰 **资产分布报表**：可视化资产配置
- 📉 **收入支出对比**：对比收入和支出变化

#### 交互式模板（需要用户输入）
- 📅 **自定义日期范围分析**：用户选择日期范围，动态生成报表
- 🔍 **账户筛选器**：根据账户模式过滤数据
- 📊 **自定义图表生成器**：用户选择数据维度和图表类型

#### AI 财务报告生成器（模板）
- 💬 **自然语言输入**：用户用自然语言描述需求（如"我想要我2025年整年的财务报告"）
- 🤖 **AI 生成 BQL**：通过 Ollama 将自然语言转换为标准化的 BQL 查询
- ✅ **自动校验**：调用 Fava 的 BQL 接口校验查询正确性
- 📈 **自动渲染**：将查询结果以 ECharts 图表形式展示

**注意**：AI 功能只是模板市场中的一个模板，不是核心功能。用户可以安装、使用或忽略它。

#### 工具模板
- 🔌 **插件推荐器**：推荐有用的 Beancount 插件和工具
- 🗂️ **账户浏览器**：交互式探索账户结构
- 📝 **模板编辑器**：在线创建和编辑自定义模板

### 4. 依赖管理
- ✅ **依赖检查**：模板自动声明依赖（Python 包、外部服务）
- 📦 **自动安装**：提示用户安装缺失的依赖
- 🔒 **安全隔离**：沙箱模式运行不受信任的模板

## 安装

```bash
pip install fava-mirato
```

如果使用 AI 模板，需要安装额外依赖：

```bash
pip install fava-mirato[ollama]
```

## 配置

在 Fava 配置文件中添加插件：

```python
# .fava/config.py
plugins = [
    "fava_mirato",
]
```

### 可选配置

```python
# 配置模板市场源（GitHub 仓库）
FAVA_MIRATO_CONFIG = {
    # 模板源（可以添加多个）
    "template_repos": [
        "https://github.com/fatsheep/fava-mirato-templates",  # 官方模板库
        # "https://github.com/yourusername/my-templates",     # 自定义模板库
    ],

    # Ollama 配置（如果使用 AI 模板）
    "ollama": {
        "url": "http://localhost:11434",
        "model": "llama2",
        "timeout": 30
    },

    # 安全设置
    "security": {
        "allow_custom_handlers": True,  # 是否允许模板自定义 Python 代码
        "sandbox_mode": True,            # 是否在沙箱中运行
    },

    # 缓存设置
    "cache": {
        "template_ttl": 3600,  # 模板缓存时间（秒）
    }
}
```

## 使用

### 访问模板市场

启动 Fava 后，在侧边栏会看到 "Mirato" 菜单项，点击进入：

- **模板市场首页**：`/mirato/` - 浏览所有可用模板
- **模板列表**：`/mirato/templates/` - 查看已安装和可用模板
- **模板详情**：`/mirato/templates/<template_id>` - 查看模板渲染效果

### 使用模板

1. 在模板市场中浏览模板
2. 点击"安装"按钮（如果需要）
3. 点击模板卡片进入详情页
4. 模板会自动执行 BQL 查询并渲染结果
5. 对于交互式模板，填写表单并提交

### 模板依赖

某些模板可能需要额外依赖：

- **AI 财务报告生成器**：需要 [Ollama](https://ollama.com) 运行在本地
- **高级图表模板**：可能需要特定的 Python 包

模板页面会显示缺失的依赖，并提供安装说明。

## 模板结构

### 模板目录结构

```
templates/my-template/
├── manifest.json       # 模板元数据和依赖声明
├── template.json      # 页面布局和组件定义
├── handler.py         # (可选) 自定义 Python 逻辑
├── requirements.txt   # (可选) Python 依赖
├── README.md         # 模板说明文档
└── screenshots/      # 预览截图
```

### manifest.json 示例

```json
{
  "id": "yearly-overview",
  "version": "1.0.0",
  "name": "年度财务概览",
  "name_i18n": {
    "en": "Yearly Financial Overview",
    "zh": "年度财务概览"
  },
  "description": "展示年度收入、支出和资产变化",
  "author": "fatsheep",
  "license": "MIT",
  "tags": ["report", "yearly", "overview"],

  "dependencies": {
    "python_packages": [],
    "external_services": [],
    "beancount_plugins": []
  },

  "capabilities": {
    "needs_user_input": false,
    "generates_dynamic_queries": false,
    "uses_ai": false
  }
}
```

### template.json 示例（静态报表）

```json
{
  "type": "static",
  "queries": [
    {
      "name": "total_income",
      "bql": "SELECT sum(position) WHERE account ~ 'Income' AND year = 2025"
    },
    {
      "name": "total_expenses",
      "bql": "SELECT sum(position) WHERE account ~ 'Expenses' AND year = 2025"
    }
  ],
  "layout": [
    {
      "type": "text",
      "content": "# 2025年度财务概览",
      "variant": "normal"
    },
    {
      "type": "metric",
      "title": "总收入",
      "value": "{{total_income.sum_position}}",
      "helper": "2025年全年收入"
    },
    {
      "type": "metric",
      "title": "总支出",
      "value": "{{total_expenses.sum_position}}",
      "helper": "2025年全年支出"
    },
    {
      "type": "chart",
      "chart_type": "bar",
      "query": "total_income",
      "x_key": "month",
      "y_key": "sum_position",
      "options": {
        "title": "月度收入趋势"
      }
    }
  ]
}
```

### template.json 示例（交互式模板）

```json
{
  "type": "interactive",
  "input_form": {
    "fields": [
      {
        "name": "natural_query",
        "type": "textarea",
        "label": "描述你想要的财务报告",
        "placeholder": "例如：我想要2025年整年的支出分析，按月份和类别展示",
        "required": true,
        "rows": 4
      },
      {
        "name": "chart_type",
        "type": "select",
        "label": "图表类型",
        "options": [
          {"value": "auto", "label": "让AI决定"},
          {"value": "bar", "label": "柱状图"},
          {"value": "line", "label": "折线图"},
          {"value": "pie", "label": "饼图"}
        ],
        "default": "auto"
      }
    ],
    "submit_button": "生成报告",
    "submit_endpoint": "/api/ai-generate"
  },
  "layout": [
    {
      "type": "alert",
      "variant": "info",
      "content": "此模板需要 Ollama 服务运行在本地。",
      "show_when": "!ollama_available"
    },
    {
      "type": "form",
      "source": "input_form"
    },
    {
      "type": "loading",
      "show_when": "is_generating",
      "message": "AI正在生成查询..."
    },
    {
      "type": "code_block",
      "language": "sql",
      "content": "{{generated_bql}}",
      "show_when": "has_result"
    },
    {
      "type": "chart",
      "data_source": "{{query_result}}",
      "chart_type": "{{chart_type}}",
      "show_when": "has_result"
    }
  ]
}
```

## 开发自定义模板

### 1. 创建简单的静态模板

在 `fava_mirato/data/templates/` 目录下创建 JSON 文件:

```bash
# 创建模板文件
cat > fava_mirato/data/templates/my-template.json << 'EOF'
{
  "id": "my-template",
  "title": "我的模板",
  "description": "这是一个示例模板",
  "queries": [
    {
      "name": "expenses",
      "bql": "SELECT account, sum(number) WHERE account ~ 'Expenses' GROUP BY account"
    }
  ],
  "layout": [
    {
      "type": "text",
      "content": "# 支出分析"
    },
    {
      "type": "chart",
      "chart_type": "pie",
      "query": "expenses",
      "x_key": "account",
      "y_key": "sum_number"
    }
  ]
}
EOF

# 重启 Fava，模板自动加载
```

### 2. 创建交互式模板（带自定义逻辑）

创建模板目录：

```bash
mkdir -p fava_mirato/data/templates/my-interactive
cd fava_mirato/data/templates/my-interactive
```

创建 `manifest.json`：

```json
{
  "id": "my-interactive",
  "version": "1.0.0",
  "name": "交互式模板示例",
  "dependencies": {
    "python_packages": ["pandas>=2.0.0"]
  },
  "capabilities": {
    "needs_user_input": true
  }
}
```

创建 `template.json`：

```json
{
  "type": "interactive",
  "input_form": {
    "fields": [
      {
        "name": "year",
        "type": "number",
        "label": "年份",
        "required": true
      }
    ],
    "submit_endpoint": "/api/my-handler"
  },
  "layout": [
    {"type": "form", "source": "input_form"},
    {"type": "chart", "data_source": "{{result}}"}
  ]
}
```

创建 `handler.py`：

```python
from fava_mirato.core.api import TemplateHandler

class MyInteractiveHandler(TemplateHandler):
    def check_dependencies(self):
        try:
            import pandas
            return {"available": True}
        except ImportError:
            return {
                "available": False,
                "error": "请安装 pandas: pip install pandas"
            }

    async def handle_request(self, user_input, context):
        year = user_input.get('year')

        # 生成 BQL 查询
        bql = f"SELECT account, sum(number) WHERE year = {year} GROUP BY account"

        # 执行查询
        result = context.execute_bql(bql)

        return {
            "result": result,
            "has_result": True
        }
```

## 架构设计

```
Fava Mirato
├── 模板市场核心 (fava_mirato/core/)
│   ├── 模板注册中心 (registry.py)
│   ├── 模板加载器 (loader.py)
│   ├── 依赖管理器 (dependencies.py)
│   ├── 模板渲染引擎 (marketplace.py)
│   ├── DSL 解析器 (dsl.py)
│   ├── 模板 API (api.py)
│   └── 插件主类 (plugin.py)
│
└── 模板集合（可扩展）
    ├── 静态报表模板
    │   ├── 年度概览
    │   ├── 月度分析
    │   └── 资产分布
    ├── 交互式模板
    │   ├── 自定义日期范围
    │   └── 账户筛选器
    ├── AI 驱动模板
    │   └── AI 财务报告生成器（需要 Ollama）
    └── 工具模板
        └── 插件推荐器
```

## 模板仓库

可以创建独立的 GitHub 仓库作为模板源：

```
fava-mirato-templates/
├── registry.json              # 模板索引
├── templates/
│   ├── yearly-overview/
│   │   ├── manifest.json
│   │   ├── template.json
│   │   └── README.md
│   ├── monthly-analysis/
│   ├── ai-financial-report/
│   │   ├── manifest.json
│   │   ├── template.json
│   │   ├── handler.py
│   │   └── requirements.txt
│   └── ...
└── README.md
```

## 开发

### 使用 uv（推荐）

```bash
# 安装 uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# 同步依赖
uv sync

# 启动开发服务器
uv run python dev.py /path/to/your/ledger.beancount --debug

# 使用示例数据
uv run python dev.py sample.bean --debug
```

### 开发指南

详细开发指南请查看 [DEVELOPMENT.md](DEVELOPMENT.md)

## 项目路线图

### Phase 1: 核心市场架构（进行中）
- [x] 模板 DSL 设计
- [x] 模板加载和渲染引擎
- [ ] 模板注册中心
- [ ] 依赖管理器
- [ ] 模板市场 UI

### Phase 2: 独立模板仓库
- [ ] 创建 `fava-mirato-templates` 仓库
- [ ] 迁移现有模板
- [ ] 创建 5-10 个示例模板
- [ ] 模板版本管理

### Phase 3: AI 模板实现
- [ ] Template Handler 机制
- [ ] AI 财务报告生成器
- [ ] Ollama 集成
- [ ] BQL 校验和优化

### Phase 4: 高级功能
- [ ] 模板搜索和分类
- [ ] 模板安装/卸载
- [ ] 自动更新检查
- [ ] 用户自定义模板源

### Phase 5: 安全和沙箱
- [ ] 模板沙箱执行
- [ ] 模板签名验证
- [ ] 权限管理
- [ ] 安全审计

### Phase 6: 社区功能
- [ ] 模板提交系统
- [ ] 模板评分和评论
- [ ] 模板使用统计
- [ ] 社区模板库

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！

特别是：
- 提交新的模板
- 改进模板 DSL
- 优化模板渲染性能
- 完善文档和示例

## 文档

完整文档请访问: **[https://fatsheep2.github.io/fava-mirato/](https://fatsheep2.github.io/fava-mirato/)**

- [安装指南](https://fatsheep2.github.io/fava-mirato/guide/installation)
- [使用指南](https://fatsheep2.github.io/fava-mirato/guide/usage)
- [模板开发指南](https://fatsheep2.github.io/fava-mirato/guide/template-development)
- [组件 API 参考](https://fatsheep2.github.io/fava-mirato/api/components)
- [示例模板](https://fatsheep2.github.io/fava-mirato/examples/templates)

## 相关链接

- [Fava](https://github.com/beancount/fava) - Beancount 的 Web 界面
- [Beancount](https://github.com/beancount/beancount) - 复式记账系统
- [Ollama](https://ollama.com) - 本地运行大语言模型
- [ECharts](https://echarts.apache.org) - 数据可视化库
