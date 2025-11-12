"""
Fava Mirato 配置示例

将此配置添加到你的 Fava 配置文件：.fava/config.py

重要：Fava 插件必须在 .fava/config.py 中配置，不能在 beancount 文件中使用 option "plugin"
"""

# 启用插件
plugins = [
    "fava_mirato",
    # 如果之前使用 fava_dashboards，可以移除或注释掉：
    # "fava_dashboards",  # 如果不需要，删除这行
]

# 可选：配置模板市场源
# 可以指向 GitHub 仓库，例如：
# FAVA_MIRATO_TEMPLATE_REPO = "https://github.com/yourusername/fava-mirato-templates"
# 或者使用 GitHub API：
# FAVA_MIRATO_TEMPLATE_REPO = "https://api.github.com/repos/yourusername/fava-mirato-templates"

# 可选：配置 Ollama（如果使用 AI 功能）
# FAVA_MIRATO_OLLAMA_URL = "http://localhost:11434"
# FAVA_MIRATO_OLLAMA_MODEL = "llama2"  # 或其他模型，如 "mistral", "codellama" 等

