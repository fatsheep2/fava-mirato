# 安装指南

## 系统要求

- Python 3.8 或更高版本
- Fava 1.22 或更高版本
- Beancount 2.3 或更高版本

## 安装方式

### 使用 pip 安装

```bash
pip install fava-mirato
```

### 从源码安装

1. 克隆仓库:

```bash
git clone https://github.com/fatsheep2/fava-mirato.git
cd fava-mirato
```

2. 安装依赖:

```bash
pip install -e .
```

### 使用 uv (推荐用于开发)

```bash
# 安装 uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# 安装项目
uv pip install -e .
```

## 配置

### 在 Beancount 文件中启用

在你的主 `.bean` 文件中添加以下配置:

```beancount
; 启用 Fava Mirato 扩展
2010-01-01 custom "fava-extension" "fava_mirato"
```

### 配置模板目录 (可选)

默认情况下,Fava Mirato 会在以下位置查找模板:

1. 内置模板目录: `fava_mirato/data/templates/`
2. 用户模板目录: `~/.fava-mirato/templates/`

你也可以自定义模板目录。在 Beancount 文件中添加:

```beancount
2010-01-01 custom "fava-extension" "fava_mirato" "{
  \"template_dir\": \"/path/to/your/templates\"
}"
```

## 验证安装

1. 启动 Fava:

```bash
fava your-file.bean
```

2. 在浏览器中打开 Fava (通常是 `http://localhost:5000`)

3. 在侧边栏中应该能看到 "Mirato 市场" 或 "Mirato" 选项

4. 点击进入,如果看到模板市场页面,说明安装成功!

## 开发模式

如果你想参与开发或测试最新功能:

```bash
# 克隆仓库
git clone https://github.com/fatsheep2/fava-mirato.git
cd fava-mirato

# 以开发模式安装
pip install -e ".[dev]"

# 运行开发服务器
python dev.py sample.bean --debug
```

## 故障排除

### 扩展未出现在侧边栏

1. 检查 Beancount 文件中是否正确添加了 `custom "fava-extension"` 指令
2. 确保 Fava 和 Fava Mirato 都已正确安装
3. 尝试重启 Fava 服务器

### 导入错误

如果遇到导入错误,确保:

1. Python 版本 >= 3.8
2. Fava 已安装: `pip install fava`
3. 所有依赖已安装: `pip install -r requirements.txt`

### 模板不显示

1. 检查模板 JSON 格式是否正确
2. 查看 Fava 服务器日志中的错误信息
3. 确保模板文件有 `.json` 扩展名

## 下一步

- [使用指南](usage.md) - 学习如何使用模板市场
- [模板开发指南](template-development.md) - 创建自己的模板
