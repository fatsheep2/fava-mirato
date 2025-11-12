# Fava Mirato 配置指南

## 配置方式

Fava 插件有两种配置方式：

1. **推荐方式**：在 `.fava/config.py` 文件中配置（更灵活）
2. **备选方式**：在 beancount 文件中使用 `custom "fava-extension"`（简单但功能有限）

**重要**：**不能**在 beancount 文件中使用 `option "plugin"`，这会导致错误：`Option 'plugin' may not be set`

## 正确配置步骤

### 1. 找到你的 beancount 文件所在目录

例如，如果你的 beancount 文件是 `/home/fatsheep/Documents/beancount/index.bean`，那么配置目录应该是：
```
/home/fatsheep/Documents/beancount/.fava/
```

### 2. 创建配置文件

在 beancount 文件所在目录创建 `.fava/config.py` 文件：

```python
# .fava/config.py

# 启用插件列表
plugins = [
    "fava_mirato",  # 添加 fava-mirato 插件
    # "fava_dashboards",  # 如果不需要，可以注释或删除这行
]

# 可选：配置模板市场源
# FAVA_MIRATO_TEMPLATE_REPO = "https://github.com/yourusername/fava-mirato-templates"

# 可选：配置 Ollama（如果使用 AI 功能）
# FAVA_MIRATO_OLLAMA_URL = "http://localhost:11434"
# FAVA_MIRATO_OLLAMA_MODEL = "llama2"
```

### 3. 如果之前有 fava_dashboards 配置

如果你之前使用了 `fava_dashboards`，现在想切换到 `fava_mirato`：

**选项 A：只使用 fava_mirato**
```python
plugins = [
    "fava_mirato",
]
```

**选项 B：同时使用两个插件**
```python
plugins = [
    "fava_dashboards",
    "fava_mirato",
]
```
（需要确保 `fava_dashboards` 已安装）

### 4. 检查 beancount 文件

**重要**：从你的 beancount 文件中删除任何 `option "plugin"` 行，例如：
```beancount
; ❌ 错误：不要这样做
option "plugin" "fava_mirato"
option "plugin" "fava_dashboards"
```

这些行会导致错误：`Option 'plugin' may not be set`

### 5. 备选方式：在 beancount 文件中配置

如果你不想创建 `.fava/config.py` 文件，也可以在 beancount 文件中使用 `custom "fava-extension"`：

```beancount
; 在 beancount 文件中添加（替换旧的 fava_dashboards）
2010-01-01 custom "fava-extension" "fava_mirato"
```

**注意**：
- 如果之前有 `custom "fava-extension" "fava_dashboards"`，需要删除或改为 `fava_mirato`
- 这种方式功能有限，推荐使用 `.fava/config.py` 方式

## 完整配置示例

假设你的 beancount 文件在 `/home/fatsheep/Documents/beancount/index.bean`：

```bash
# 创建配置目录
mkdir -p /home/fatsheep/Documents/beancount/.fava

# 创建配置文件
cat > /home/fatsheep/Documents/beancount/.fava/config.py << 'EOF'
plugins = [
    "fava_mirato",
]
EOF
```

## 验证配置

启动 Fava 后，检查：
1. 侧边栏是否出现 "Mirato" 菜单项
2. 控制台是否有错误信息
3. 如果看到 "Importing module 'fava_dashboards' failed"，说明配置中还有 `fava_dashboards`，需要移除或安装它

## 常见问题

### Q: 为什么不能使用 `option "plugin"`？

A: Fava 的插件系统使用 Python 配置文件（`.fava/config.py`），而不是 beancount 的 `option` 指令。这是 Fava 的设计决定。

### Q: 如何找到配置文件位置？

A: Fava 会在 beancount 文件所在目录查找 `.fava/config.py`。例如：
- Beancount 文件：`/path/to/ledger.beancount`
- 配置文件：`/path/to/.fava/config.py`

### Q: 配置后插件还是不显示？

A: 检查：
1. 插件是否正确安装：`uv pip list | grep fava-mirato`
2. 配置文件语法是否正确（Python 语法）
3. 重启 Fava 服务器
4. 查看 Fava 启动日志中的错误信息


## 标准模板 DSL

Mirato 现在支持在 `fava_mirato/templates/marketplace/` 目录下放置 JSON 模板，每个模板包含：

- `id`：模板唯一 ID（用于路由）
- `queries`：命名 BQL 查询集合
- `layout`：由 text / metric / chart / table 组件组成的页面布局
- `{{query.field}}` 占位符：在文本或指标中渲染查询结果

运行时会自动执行所有查询，并将结果填充到页面组件中。

示例模板参见 `yearly_overview.json`。
