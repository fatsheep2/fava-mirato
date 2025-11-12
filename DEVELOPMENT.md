# 开发指南

## 使用 uv 管理项目

### 初始化项目

```bash
# 安装 uv（如果还没有）
curl -LsSf https://astral.sh/uv/install.sh | sh

# 同步依赖
uv sync

# 如果需要 AI 功能
uv sync --extra ollama
```

### 安装项目（可编辑模式）

```bash
# 使用 uv 安装项目
uv pip install -e .

# 或者直接使用 uv run
uv run python -m fava_mirato
```

## 调试开发

### 方法 1: 使用开发脚本（推荐）

```bash
# 使用开发脚本启动
uv run python dev.py /path/to/your/ledger.beancount

# 或者设置环境变量
export BEANCOUNT_FILE=/path/to/your/ledger.beancount
uv run python dev.py

# 启用调试模式
uv run python dev.py /path/to/your/ledger.beancount --debug

# 指定端口
uv run python dev.py /path/to/your/ledger.beancount --port 8080

# 自动打开浏览器
uv run python dev.py /path/to/your/ledger.beancount --open-browser
```

### 方法 2: 直接使用 fava 命令

```bash
# 确保项目已安装
uv pip install -e .

# 启动 fava（需要指定 beancount 文件路径）
uv run fava /path/to/your/ledger.beancount

# 或者使用环境变量
export BEANCOUNT_FILE=/path/to/your/ledger.beancount
uv run fava $BEANCOUNT_FILE
```

### 方法 3: 使用 Python 直接运行

```bash
# 激活 uv 环境
source .venv/bin/activate  # Linux/Mac
# 或
.venv\Scripts\activate  # Windows

# 运行 fava
fava /path/to/your/ledger.beancount
```

## 配置 Fava

在你的 beancount 文件所在目录创建 `.fava/config.py` 文件：

```python
# .fava/config.py

# 启用插件
plugins = [
    "fava_mirato",
]

# 可选：配置模板市场源
# FAVA_MIRATO_TEMPLATE_REPO = "https://github.com/yourusername/fava-mirato-templates"

# 可选：配置 Ollama（如果使用 AI 功能）
# FAVA_MIRATO_OLLAMA_URL = "http://localhost:11434"
# FAVA_MIRATO_OLLAMA_MODEL = "llama2"
```

或者直接在 beancount 文件中配置：

```beancount
; 在 beancount 文件中添加
2010-01-01 custom "fava-extension" "fava_mirato"
```

**注意**：不要使用 `option "plugin"`，这会导致错误：`Option 'plugin' may not be set`

## 开发工作流

### 1. 修改代码后重新加载

Fava 在调试模式下支持自动重载。使用 `--debug` 参数启动：

```bash
uv run python dev.py /path/to/your/ledger.beancount --debug
```

修改 Python 代码后，Fava 会自动重新加载插件。

### 2. 修改前端代码

修改 `fava_mirato/templates/mirato.html` 或 `fava_mirato/static/mirato.js` 后：

1. 刷新浏览器（硬刷新: Ctrl+Shift+R 或 Cmd+Shift+R）
2. 如果修改了静态文件，可能需要清除浏览器缓存

### 3. 调试技巧

#### 查看日志

Fava 的日志会输出到控制台。在调试模式下，会显示更详细的信息。

#### 浏览器开发者工具

1. 打开浏览器开发者工具（F12）
2. 查看 Console 标签页查看 JavaScript 错误
3. 查看 Network 标签页查看 API 请求

#### Python 调试

在代码中添加 `print()` 或使用调试器：

```python
# 在代码中添加断点
import pdb; pdb.set_trace()

# 或使用 logging
import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)
logger.debug("调试信息")
```

### 4. 测试 API

可以使用 curl 或 httpie 测试 API：

```bash
# 获取账户列表
curl http://localhost:5000/mirato/api/accounts

# 执行查询
curl -X POST http://localhost:5000/mirato/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT account, sum(number) WHERE account ~ \"Expenses\" GROUP BY account"}'
```

## 常见问题

### Q: 插件没有出现在 Fava 侧边栏？

A: 检查：
1. 插件是否正确安装：`uv pip list | grep fava-mirato`
2. 配置文件中是否正确添加了插件
3. 查看 Fava 启动日志是否有错误

### Q: 静态文件（JS/CSS）无法加载？

A: 检查：
1. 静态文件路由是否正确注册
2. 浏览器控制台是否有 404 错误
3. 文件路径是否正确

### Q: 模板无法加载？

A: 检查：
1. 模板文件路径是否正确
2. 网络连接是否正常（如果从 GitHub 加载）
3. 查看浏览器 Network 标签页的请求状态

### Q: API 请求失败？

A: 检查：
1. API 路由是否正确注册
2. 查看浏览器控制台的错误信息
3. 检查后端日志

## 项目结构说明

```
fava-mirato/
├── fava_mirato/          # 插件主代码
│   ├── plugin.py        # 插件主类（Fava 扩展）
│   ├── api.py           # API 路由
│   ├── template_manager.py  # 模板管理
│   ├── ollama_client.py # Ollama 客户端
│   ├── templates/       # HTML 模板
│   └── static/          # 静态文件（JS/CSS）
├── dev.py               # 开发脚本
├── pyproject.toml       # 项目配置
└── DEVELOPMENT.md       # 本文件
```

## 下一步

- 查看 [USAGE.md](USAGE.md) 了解使用指南
- 查看 [README.md](README.md) 了解项目概述

