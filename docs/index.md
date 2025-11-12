# Fava Mirato

> 一个灵活、强大的 Fava 扩展，提供模板市场功能，让你可以轻松创建和分享财务报表模板。

## 特性

- **模板市场**: 浏览、安装和使用预制的财务报表模板
- **灵活的模板语法**: 基于 Jinja2 的模板系统,不受 YAML 限制
- **强大的可视化**: 直接集成 ECharts,创建各种炫酷的图表
- **BQL 查询支持**: 使用 Beancount 查询语言直接查询财务数据
- **快速导航**: 已安装的模板显示在快速访问栏中
- **组件化设计**: 支持文本、指标、表格、图表等多种组件类型

## 快速开始

### 安装

```bash
pip install fava-mirato
```

或者从源码安装:

```bash
git clone https://github.com/fatsheep2/fava-mirato.git
cd fava-mirato
pip install -e .
```

### 在 Beancount 文件中启用

在你的 `.bean` 文件中添加以下行:

```beancount
2010-01-01 custom "fava-extension" "fava_mirato"
```

### 启动 Fava

```bash
fava your-file.bean
```

然后在浏览器中访问 Fava,你会在侧边栏看到 "Mirato 市场" 选项。

## 文档导航

- [安装指南](guide/installation.md) - 详细的安装说明
- [使用指南](guide/usage.md) - 如何使用模板市场
- [模板开发指南](guide/template-development.md) - 创建自己的模板
- [组件参考](api/components.md) - 所有可用组件的详细说明
- [示例模板](examples/templates.md) - 模板示例和最佳实践

## 截图

### 模板市场首页

![模板市场](images/marketplace.png)

### 模板详情页

![模板详情](images/template-detail.png)

## 贡献

欢迎提交 Pull Request 和 Issue!

1. Fork 本仓库
2. 创建你的特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交你的改动 (`git commit -m 'Add some amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 打开一个 Pull Request

## 许可证

MIT License

## 致谢

- [Fava](https://github.com/beancount/fava) - 优秀的 Beancount Web 界面
- [Beancount](https://github.com/beancount/beancount) - 复式记账工具
- [ECharts](https://echarts.apache.org/) - 强大的可视化库
