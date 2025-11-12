/**
 * Mirato 前端 JavaScript
 */

class MiratoApp {
  constructor() {
    this.apiBase = '/mirato/api';
    this.currentQuery = '';
    this.currentResult = null;
    this.chartInstance = null;
    this.ollamaAvailable = false;
    
    this.init();
  }

  async init() {
    this.setupEventListeners();
    await this.loadAccounts();
    await this.loadTemplates();
    await this.checkOllama();
  }

  setupEventListeners() {
    // 标签切换
    document.querySelectorAll('.mirato-tab').forEach(tab => {
      tab.addEventListener('click', (e) => {
        const tabName = e.target.dataset.tab;
        this.switchTab(tabName);
      });
    });

    // 执行查询
    document.getElementById('btn-execute').addEventListener('click', () => {
      this.executeQuery();
    });

    // 清空
    document.getElementById('btn-clear').addEventListener('click', () => {
      document.getElementById('bql-editor').value = '';
      this.clearResult();
    });

    // AI 优化
    document.getElementById('btn-ai-optimize').addEventListener('click', () => {
      this.optimizeQuery();
    });

    // AI 建议图表
    document.getElementById('btn-ai-suggest-chart').addEventListener('click', () => {
      this.suggestChartType();
    });

    // AI 生成描述
    document.getElementById('btn-ai-describe').addEventListener('click', () => {
      this.generateDescription();
    });

    // 图表类型选择
    document.getElementById('chart-type').addEventListener('change', (e) => {
      this.renderChart(e.target.value);
    });

    // 模板搜索
    document.getElementById('template-search').addEventListener('input', (e) => {
      this.filterTemplates(e.target.value);
    });

    // Enter 键执行查询
    document.getElementById('bql-editor').addEventListener('keydown', (e) => {
      if (e.ctrlKey && e.key === 'Enter') {
        this.executeQuery();
      }
    });
  }

  switchTab(tabName) {
    document.querySelectorAll('.mirato-tab').forEach(tab => {
      tab.classList.remove('active');
    });
    document.querySelectorAll('.mirato-tab-content').forEach(content => {
      content.classList.remove('active');
    });

    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
    document.getElementById(`tab-${tabName}`).classList.add('active');
  }

  async loadAccounts() {
    try {
      const response = await fetch(`${this.apiBase}/accounts`);
      const data = await response.json();
      
      if (data.success) {
        const container = document.getElementById('account-info');
        container.innerHTML = '';
        
        data.data.forEach(account => {
          const item = document.createElement('div');
          item.className = 'mirato-account-item';
          item.textContent = account.name;
          item.title = `类型: ${account.type}`;
          item.addEventListener('click', () => {
            this.insertAccount(account.name);
          });
          container.appendChild(item);
        });
      }
    } catch (error) {
      console.error('加载账户失败:', error);
    }
  }

  insertAccount(accountName) {
    const editor = document.getElementById('bql-editor');
    const cursorPos = editor.selectionStart;
    const textBefore = editor.value.substring(0, cursorPos);
    const textAfter = editor.value.substring(cursorPos);
    
    editor.value = textBefore + accountName + textAfter;
    editor.focus();
    editor.setSelectionRange(cursorPos + accountName.length, cursorPos + accountName.length);
  }

  async loadTemplates() {
    try {
      const response = await fetch(`${this.apiBase}/templates/list`);
      const data = await response.json();
      
      if (data.success) {
        this.templates = data.data;
        this.renderTemplates(this.templates);
      } else {
        document.getElementById('template-list').innerHTML = 
          '<div class="mirato-empty-state">无法加载模板</div>';
      }
    } catch (error) {
      console.error('加载模板失败:', error);
      document.getElementById('template-list').innerHTML = 
        '<div class="mirato-empty-state">无法连接到模板市场</div>';
    }
  }

  renderTemplates(templates) {
    const container = document.getElementById('template-list');
    
    if (templates.length === 0) {
      container.innerHTML = '<div class="mirato-empty-state">暂无模板</div>';
      return;
    }

    container.innerHTML = '';
    templates.forEach(template => {
      const item = document.createElement('div');
      item.className = 'mirato-template-item';
      item.innerHTML = `
        <h4>${template.name}</h4>
        <p>${template.path}</p>
      `;
      item.addEventListener('click', () => {
        this.loadTemplate(template.path);
      });
      container.appendChild(item);
    });
  }

  filterTemplates(searchTerm) {
    if (!this.templates) return;
    
    const filtered = this.templates.filter(t => 
      t.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      t.path.toLowerCase().includes(searchTerm.toLowerCase())
    );
    this.renderTemplates(filtered);
  }

  async loadTemplate(templatePath) {
    try {
      const response = await fetch(`${this.apiBase}/templates/load`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ path: templatePath }),
      });
      
      const data = await response.json();
      
      if (data.success) {
        document.getElementById('bql-editor').value = data.rendered_bql;
        this.switchTab('editor');
        // 自动执行查询
        // this.executeQuery();
      } else {
        alert('加载模板失败: ' + data.error);
      }
    } catch (error) {
      console.error('加载模板失败:', error);
      alert('加载模板失败');
    }
  }

  async executeQuery() {
    const query = document.getElementById('bql-editor').value.trim();
    
    if (!query) {
      alert('请输入查询');
      return;
    }

    this.currentQuery = query;
    const resultContainer = document.getElementById('query-result');
    resultContainer.innerHTML = '<div class="mirato-loading">执行查询中...</div>';

    try {
      const response = await fetch(`${this.apiBase}/query`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ query }),
      });

      const data = await response.json();

      if (data.success) {
        this.currentResult = data;
        this.renderResult(data);
      } else {
        resultContainer.innerHTML = `
          <div class="mirato-empty-state">
            <p style="color: #dc3545;">查询错误: ${data.error}</p>
          </div>
        `;
      }
    } catch (error) {
      console.error('执行查询失败:', error);
      resultContainer.innerHTML = `
        <div class="mirato-empty-state">
          <p style="color: #dc3545;">执行查询失败: ${error.message}</p>
        </div>
      `;
    }
  }

  renderResult(result) {
    const container = document.getElementById('query-result');
    
    if (result.row_count === 0) {
      container.innerHTML = '<div class="mirato-empty-state">查询结果为空</div>';
      return;
    }

    // 默认显示表格
    this.renderTable(result);
    
    // 如果有图表类型选择，尝试渲染图表
    const chartType = document.getElementById('chart-type').value;
    if (chartType && chartType !== 'table') {
      this.renderChart(chartType);
    }
  }

  renderTable(result) {
    const container = document.getElementById('query-result');
    
    let html = '<table class="mirato-table"><thead><tr>';
    result.columns.forEach(col => {
      html += `<th>${this.escapeHtml(col)}</th>`;
    });
    html += '</tr></thead><tbody>';
    
    result.rows.forEach(row => {
      html += '<tr>';
      row.forEach(cell => {
        html += `<td>${this.escapeHtml(cell || '')}</td>`;
      });
      html += '</tr>';
    });
    
    html += '</tbody></table>';
    html += `<div style="margin-top: 10px; color: #666; font-size: 12px;">
      共 ${result.row_count} 行数据
    </div>`;
    
    container.innerHTML = html;
  }

  renderChart(chartType) {
    if (!this.currentResult || this.currentResult.row_count === 0) {
      return;
    }

    const container = document.getElementById('query-result');
    
    // 创建图表容器
    const chartContainer = document.createElement('div');
    chartContainer.id = 'chart-container';
    chartContainer.className = 'mirato-chart';
    
    // 如果已有表格，在表格后添加图表，否则替换
    const existingChart = document.getElementById('chart-container');
    if (existingChart) {
      existingChart.remove();
    }
    
    const table = container.querySelector('.mirato-table');
    if (table) {
      table.parentNode.insertBefore(chartContainer, table.nextSibling);
    } else {
      container.innerHTML = '';
      container.appendChild(chartContainer);
    }

    // 初始化 ECharts
    if (!this.chartInstance) {
      this.chartInstance = echarts.init(chartContainer);
    }

    // 准备数据
    const columns = this.currentResult.columns;
    const rows = this.currentResult.rows;

    let option = {};

    switch (chartType) {
      case 'line':
        option = this.createLineChartOption(columns, rows);
        break;
      case 'bar':
        option = this.createBarChartOption(columns, rows);
        break;
      case 'pie':
        option = this.createPieChartOption(columns, rows);
        break;
      case 'scatter':
        option = this.createScatterChartOption(columns, rows);
        break;
      default:
        return;
    }

    this.chartInstance.setOption(option);
    
    // 响应式
    window.addEventListener('resize', () => {
      this.chartInstance?.resize();
    });
  }

  createLineChartOption(columns, rows) {
    // 假设第一列是 X 轴，其他列是 Y 轴
    const xAxisData = rows.map(row => row[0]);
    const series = [];

    for (let i = 1; i < columns.length; i++) {
      series.push({
        name: columns[i],
        type: 'line',
        data: rows.map(row => {
          const val = parseFloat(row[i]);
          return isNaN(val) ? 0 : val;
        }),
      });
    }

    return {
      title: {
        text: '折线图',
      },
      tooltip: {
        trigger: 'axis',
      },
      legend: {
        data: columns.slice(1),
      },
      xAxis: {
        type: 'category',
        data: xAxisData,
      },
      yAxis: {
        type: 'value',
      },
      series: series,
    };
  }

  createBarChartOption(columns, rows) {
    const xAxisData = rows.map(row => row[0]);
    const series = [];

    for (let i = 1; i < columns.length; i++) {
      series.push({
        name: columns[i],
        type: 'bar',
        data: rows.map(row => {
          const val = parseFloat(row[i]);
          return isNaN(val) ? 0 : val;
        }),
      });
    }

    return {
      title: {
        text: '柱状图',
      },
      tooltip: {
        trigger: 'axis',
      },
      legend: {
        data: columns.slice(1),
      },
      xAxis: {
        type: 'category',
        data: xAxisData,
      },
      yAxis: {
        type: 'value',
      },
      series: series,
    };
  }

  createPieChartOption(columns, rows) {
    // 假设第一列是名称，第二列是数值
    const data = rows.map(row => ({
      name: row[0],
      value: parseFloat(row[1]) || 0,
    }));

    return {
      title: {
        text: '饼图',
      },
      tooltip: {
        trigger: 'item',
      },
      series: [
        {
          type: 'pie',
          data: data,
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowOffsetX: 0,
              shadowColor: 'rgba(0, 0, 0, 0.5)',
            },
          },
        },
      ],
    };
  }

  createScatterChartOption(columns, rows) {
    // 假设前两列是 X 和 Y 坐标
    const data = rows.map(row => [
      parseFloat(row[0]) || 0,
      parseFloat(row[1]) || 0,
    ]);

    return {
      title: {
        text: '散点图',
      },
      tooltip: {
        trigger: 'item',
      },
      xAxis: {
        type: 'value',
        name: columns[0],
      },
      yAxis: {
        type: 'value',
        name: columns[1],
      },
      series: [
        {
          type: 'scatter',
          data: data,
        },
      ],
    };
  }

  clearResult() {
    document.getElementById('query-result').innerHTML = 
      '<div class="mirato-empty-state"><p>在左侧输入 BQL 查询并执行，查看结果</p></div>';
    if (this.chartInstance) {
      this.chartInstance.dispose();
      this.chartInstance = null;
    }
    this.currentResult = null;
  }

  async checkOllama() {
    try {
      const response = await fetch(`${this.apiBase}/ollama/available`);
      const data = await response.json();
      this.ollamaAvailable = data.available;
      
      if (!this.ollamaAvailable) {
        // 隐藏 AI 相关按钮
        document.querySelectorAll('[id^="btn-ai"]').forEach(btn => {
          btn.style.display = 'none';
        });
      }
    } catch (error) {
      console.error('检查 Ollama 失败:', error);
      this.ollamaAvailable = false;
    }
  }

  async optimizeQuery() {
    if (!this.currentQuery) {
      alert('请先输入查询');
      return;
    }

    const btn = document.getElementById('btn-ai-optimize');
    const originalText = btn.innerHTML;
    btn.innerHTML = '优化中...';
    btn.disabled = true;

    try {
      const response = await fetch(`${this.apiBase}/ollama/optimize`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: this.currentQuery,
          result: this.currentResult,
        }),
      });

      const data = await response.json();

      if (data.success) {
        this.showAIInsights(data.response);
      } else {
        alert('优化失败: ' + data.error);
      }
    } catch (error) {
      console.error('优化查询失败:', error);
      alert('优化查询失败');
    } finally {
      btn.innerHTML = originalText;
      btn.disabled = false;
    }
  }

  async suggestChartType() {
    if (!this.currentResult) {
      alert('请先执行查询');
      return;
    }

    const btn = document.getElementById('btn-ai-suggest-chart');
    const originalText = btn.innerHTML;
    btn.innerHTML = '分析中...';
    btn.disabled = true;

    try {
      const response = await fetch(`${this.apiBase}/ollama/suggest-chart`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          result: this.currentResult,
        }),
      });

      const data = await response.json();

      if (data.success) {
        this.showAIInsights(data.response);
      } else {
        alert('建议失败: ' + data.error);
      }
    } catch (error) {
      console.error('获取建议失败:', error);
      alert('获取建议失败');
    } finally {
      btn.innerHTML = originalText;
      btn.disabled = false;
    }
  }

  async generateDescription() {
    if (!this.currentResult) {
      alert('请先执行查询');
      return;
    }

    const btn = document.getElementById('btn-ai-describe');
    const originalText = btn.innerHTML;
    btn.innerHTML = '生成中...';
    btn.disabled = true;

    try {
      const chartType = document.getElementById('chart-type').value;
      const response = await fetch(`${this.apiBase}/ollama/describe`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          result: this.currentResult,
          chart_type: chartType,
        }),
      });

      const data = await response.json();

      if (data.success) {
        this.showAIInsights(data.response);
      } else {
        alert('生成描述失败: ' + data.error);
      }
    } catch (error) {
      console.error('生成描述失败:', error);
      alert('生成描述失败');
    } finally {
      btn.innerHTML = originalText;
      btn.disabled = false;
    }
  }

  showAIInsights(content) {
    const panel = document.getElementById('ai-insights');
    const contentDiv = document.getElementById('ai-content');
    contentDiv.textContent = content;
    panel.style.display = 'block';
    panel.scrollIntoView({ behavior: 'smooth' });
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

// 初始化应用
document.addEventListener('DOMContentLoaded', () => {
  new MiratoApp();
});

