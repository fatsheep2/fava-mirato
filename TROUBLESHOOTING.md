# Fava Mirato 故障排查指南

## 问题：侧边栏点击后看到的不是市场首页

### 症状
- 点击侧边栏 "Mirato" 链接
- 跳转到 `/<bfile>/extension/mirato/`
- 但页面不是模板市场首页（没有搜索框、模板卡片等）

### 可能的原因

#### 1. 模板加载问题

**检查**：
```bash
ls -la fava_mirato/templates/mirato_home.html
```

**解决**：
如果文件不存在，说明 HTML 模板没有创建。文件应该存在并且大小 > 5KB。

#### 2. 路由注册问题

**检查**：
启动 Fava，在终端查找这一行：
```
INFO:fava_mirato.plugin:Fava Mirato initialized successfully!
```

如果看到错误信息，说明插件初始化失败。

**解决**：
查看完整的错误堆栈，根据错误信息修复。

#### 3. TemplateRegistry 初始化失败

**检查**：
在终端查找：
```
INFO:fava_mirato.plugin:Scanning local templates...
```

**可能的错误**：
- `template_registry.py` 中有语法错误
- 模板目录不存在

**解决**：
```bash
# 检查目录
ls -la fava_mirato/templates/marketplace/

# 应该看到：
# welcome.json
# simple-expenses.json
# account-balances.json
# yearly_overview.json
```

#### 4. 依赖问题

**检查**：
```python
# 在 Python 中测试
python3 -c "from fava_mirato.template_registry import TemplateRegistry; print('OK')"
```

**可能的错误**：
```
ModuleNotFoundError: No module named 'requests'
```

**解决**：
```bash
uv sync
# 或
pip install requests pyyaml aiohttp
```

#### 5. Flask 路由冲突

**检查**：
查看终端输出中是否有路由冲突的警告。

**解决**：
确保没有其他插件使用相同的路由路径。

### 诊断步骤

#### 步骤 1：启用详细日志

修改 `dev.py` 或在启动前设置：
```bash
export PYTHONVERBOSE=1
uv run python dev.py sample.bean --debug 2>&1 | tee fava.log
```

#### 步骤 2：测试核心组件

```python
# test_components.py
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

print("Testing imports...")

try:
    from fava_mirato.template_registry import TemplateRegistry
    print("✅ TemplateRegistry")
except Exception as e:
    print(f"❌ TemplateRegistry: {e}")

try:
    from fava_mirato.dependency_manager import DependencyManager
    print("✅ DependencyManager")
except Exception as e:
    print(f"❌ DependencyManager: {e}")

try:
    from fava_mirato.template_loader import TemplateLoader
    print("✅ TemplateLoader")
except Exception as e:
    print(f"❌ TemplateLoader: {e}")

try:
    from fava_mirato.template_api import TemplateContext, TemplateHandler
    print("✅ TemplateAPI")
except Exception as e:
    print(f"❌ TemplateAPI: {e}")

print("\nTesting TemplateRegistry...")
try:
    registry = TemplateRegistry()
    templates = registry.scan_local()
    print(f"✅ Found {len(templates)} templates")
    for t in templates:
        print(f"   - {t.id}: {t.name}")
except Exception as e:
    print(f"❌ TemplateRegistry.scan_local(): {e}")
    import traceback
    traceback.print_exc()
```

运行：
```bash
python3 test_components.py
```

#### 步骤 3：检查 Fava 配置

查看 Fava 是否正确加载了插件：

访问 Fava，在任意页面查看 HTML 源代码，搜索 "mirato"。
如果在侧边栏看到 "Mirato" 链接，说明插件已加载。

#### 步骤 4：手动测试路由

启动 Fava 后，使用 curl 测试：

```bash
# 测试 API（应该返回 JSON）
curl http://localhost:5001/mirato/api/templates/list

# 测试市场首页（应该返回 HTML）
curl http://localhost:5001/sample/mirato/ | head -20

# 测试模板详情
curl http://localhost:5001/sample/mirato/templates/welcome | head -20
```

### 常见错误和解决方案

#### 错误 1：ImportError

```
ImportError: cannot import name 'TemplateRegistry'
```

**原因**：文件名错误或文件不存在

**解决**：
```bash
ls -la fava_mirato/template_*.py
# 应该看到：
# template_api.py
# template_dsl.py
# template_loader.py
# template_manager.py (旧的)
# template_registry.py
```

#### 错误 2：Jinja2 TemplateNotFound

```
jinja2.exceptions.TemplateNotFound: mirato_home.html
```

**原因**：模板文件路径错误或模板加载器未正确配置

**解决**：
```bash
# 检查文件
ls -la fava_mirato/templates/mirato_home.html

# 检查 plugin.py 中的 _ensure_template_loader 调用
grep -n "_ensure_template_loader" fava_mirato/plugin.py
```

#### 错误 3：AttributeError

```
AttributeError: 'NoneType' object has no attribute 'list_all'
```

**原因**：`template_registry` 未初始化

**解决**：
检查 `setup()` 方法中是否正确初始化了 `self.template_registry`。

#### 错误 4：路由返回 404

**原因**：路由未注册或路径错误

**调试**：
在 `plugin.py` 的路由函数中添加 print：

```python
@self.app.route("/<bfile>/extension/mirato/")
def extension_report_mirato(bfile: str):
    print(f"🔍 extension_report_mirato called with bfile={bfile}")
    return mirato_home(bfile)
```

### 验证清单

运行以下命令，确保所有组件正常：

```bash
# ✅ 核心文件存在
ls fava_mirato/template_registry.py
ls fava_mirato/dependency_manager.py
ls fava_mirato/template_loader.py
ls fava_mirato/template_api.py
ls fava_mirato/plugin.py
ls fava_mirato/api.py

# ✅ HTML 模板存在
ls fava_mirato/templates/mirato_home.html
ls fava_mirato/templates/mirato_template_deps_missing.html
ls fava_mirato/templates/mirato_template_error.html
ls fava_mirato/templates/mirato_template_interactive.html

# ✅ 示例模板存在
ls fava_mirato/templates/marketplace/welcome.json
ls fava_mirato/templates/marketplace/simple-expenses.json
ls fava_mirato/templates/marketplace/account-balances.json

# ✅ Python 导入正常
python3 -c "from fava_mirato.template_registry import TemplateRegistry; print('OK')"
python3 -c "from fava_mirato.dependency_manager import DependencyManager; print('OK')"
python3 -c "from fava_mirato.template_loader import TemplateLoader; print('OK')"
python3 -c "from fava_mirato.template_api import TemplateContext; print('OK')"

# ✅ 依赖安装正常
python3 -c "import requests; import yaml; import aiohttp; print('Dependencies OK')"
```

### 获取帮助

如果以上步骤都无法解决问题，请提供：

1. **完整的错误日志**：
   ```bash
   uv run python dev.py sample.bean --debug 2>&1 | tee error.log
   ```

2. **访问页面的截图或 HTML 源代码**：
   - 点击侧边栏 "Mirato" 后看到的页面
   - 浏览器开发者工具（F12）的 Console 和 Network 标签

3. **环境信息**：
   ```bash
   python3 --version
   uv --version
   ls -la fava_mirato/ | head -20
   ```

4. **测试结果**：
   ```bash
   # 运行上面的"验证清单"并提供输出
   ```

这些信息可以帮助快速定位问题。
