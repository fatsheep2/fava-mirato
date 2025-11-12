/** @jsx JSX.h */
import * as b from "../utils.ts";
import { JSX } from "../jsx/jsx-runtime.ts";
import { mainTitle } from "../common.ts";

/**
 * 财务健康度评分算法
 * 基于多个财务指标计算综合健康度分数
 */
const calculateFinancialHealth = (
  assets: number,
  liabilities: number,
  monthlyIncome: number,
  monthlyExpenses: number,
  emergencyFund: number,
  investmentRatio: number
) => {
  // 基础指标计算
  const netWorth = assets - liabilities;
  const savingsRate = monthlyIncome > 0 ? ((monthlyIncome - monthlyExpenses) / monthlyIncome) * 100 : 0;
  const debtRatio = assets > 0 ? (liabilities / assets) * 100 : 0;
  const emergencyFundRatio = monthlyExpenses > 0 ? (emergencyFund / monthlyExpenses) : 0;
  
  // 各项指标评分 (0-100分)
  const scores = {
    // 储蓄率评分 (40%权重)
    savingsScore: Math.min(100, Math.max(0, savingsRate * 2)), // 50%储蓄率 = 100分
    
    // 负债率评分 (25%权重) - 负债率越低分数越高
    debtScore: Math.max(0, 100 - debtRatio * 2), // 0%负债率 = 100分
    
    // 净资产评分 (20%权重)
    netWorthScore: netWorth > 0 ? Math.min(100, 50 + (netWorth / 100000) * 10) : 0,
    
    // 应急基金评分 (10%权重)
    emergencyScore: Math.min(100, emergencyFundRatio * 20), // 6个月应急基金 = 100分
    
    // 投资比例评分 (5%权重)
    investmentScore: Math.min(100, investmentRatio * 100)
  };
  
  // 加权总分
  const totalScore = 
    scores.savingsScore * 0.4 +
    scores.debtScore * 0.25 +
    scores.netWorthScore * 0.2 +
    scores.emergencyScore * 0.1 +
    scores.investmentScore * 0.05;
  
  return {
    totalScore: Math.round(totalScore),
    scores,
    metrics: {
      netWorth,
      savingsRate,
      debtRatio,
      emergencyFundRatio,
      investmentRatio
    },
    grade: totalScore >= 90 ? 'A+' :
           totalScore >= 80 ? 'A' :
           totalScore >= 70 ? 'B+' :
           totalScore >= 60 ? 'B' :
           totalScore >= 50 ? 'C+' :
           totalScore >= 40 ? 'C' :
           totalScore >= 30 ? 'D' : 'F'
  };
};

/**
 * 财务健康度总览脚本
 */
const healthOverviewScript: b.ScriptFunction = (ledger, panel) => {
  const currencyFormatter = b.createCurrencyFormatter(ledger.ccy);
  const isMobile = b.getDeviceType() === 'mobile';
  
  // 获取各项财务数据
  const assets = b.safeGet(panel.queries[0].result[0], 'value.' + ledger.ccy, 0);
  const liabilities = b.safeGet(panel.queries[1].result[0], 'value.' + ledger.ccy, 0);
  const monthlyIncome = Math.abs(b.safeGet(panel.queries[2].result[0], 'value.' + ledger.ccy, 0));
  const monthlyExpenses = b.safeGet(panel.queries[3].result[0], 'value.' + ledger.ccy, 0);
  const emergencyFund = b.safeGet(panel.queries[4].result[0], 'value.' + ledger.ccy, 0);
  const investments = b.safeGet(panel.queries[5].result[0], 'value.' + ledger.ccy, 0);
  
  // 计算投资比例
  const investmentRatio = assets > 0 ? investments / assets : 0;
  
  // 计算财务健康度
  const health = calculateFinancialHealth(
    assets, liabilities, monthlyIncome, monthlyExpenses, emergencyFund, investmentRatio
  );
  
  // 根据分数确定颜色
  const getHealthColor = (score: number) => {
    if (score >= 80) return '#3daf46'; // 绿色 - 优秀
    if (score >= 60) return '#fac858'; // 黄色 - 良好
    if (score >= 40) return '#ff8c00'; // 橙色 - 一般
    return '#af3d3d'; // 红色 - 需要改进
  };
  
  const healthColor = getHealthColor(health.totalScore);
  const fontSize = b.getResponsiveFontSize(48);
  const smallFontSize = b.getResponsiveFontSize(16);
  
  return `
    <div style="
      text-align: center; 
      padding: ${isMobile ? '15px' : '20px'};
      background: linear-gradient(135deg, ${healthColor}20, ${healthColor}10);
      border-radius: 8px;
      border: 2px solid ${healthColor}40;
    ">
      <div style="
        font-size: ${fontSize}px; 
        font-weight: bold; 
        color: ${healthColor};
        margin-bottom: 8px;
      ">${health.totalScore}分</div>
      
      <div style="
        font-size: ${smallFontSize}px; 
        color: ${healthColor};
        font-weight: 600;
        margin-bottom: 12px;
      ">财务健康度: ${health.grade}</div>
      
      <div style="
        font-size: ${b.getResponsiveFontSize(12)}px; 
        color: #666;
        line-height: 1.4;
      ">
        <div>净资产: ${currencyFormatter.format(health.metrics.netWorth)}</div>
        <div>储蓄率: ${health.metrics.savingsRate.toFixed(1)}%</div>
        <div>负债率: ${health.metrics.debtRatio.toFixed(1)}%</div>
      </div>
    </div>
  `;
};

/**
 * 财务指标雷达图脚本
 */
const healthRadarScript: b.ScriptFunction = (ledger, panel) => {
  const currencyFormatter = b.createCurrencyFormatter(ledger.ccy);
  const isMobile = b.getDeviceType() === 'mobile';
  
  // 获取各项财务数据
  const assets = b.safeGet(panel.queries[0].result[0], 'value.' + ledger.ccy, 0);
  const liabilities = b.safeGet(panel.queries[1].result[0], 'value.' + ledger.ccy, 0);
  const monthlyIncome = Math.abs(b.safeGet(panel.queries[2].result[0], 'value.' + ledger.ccy, 0));
  const monthlyExpenses = b.safeGet(panel.queries[3].result[0], 'value.' + ledger.ccy, 0);
  const emergencyFund = b.safeGet(panel.queries[4].result[0], 'value.' + ledger.ccy, 0);
  const investments = b.safeGet(panel.queries[5].result[0], 'value.' + ledger.ccy, 0);
  
  const investmentRatio = assets > 0 ? investments / assets : 0;
  
  // 计算财务健康度
  const health = calculateFinancialHealth(
    assets, liabilities, monthlyIncome, monthlyExpenses, emergencyFund, investmentRatio
  );
  
  return {
    tooltip: {
      trigger: 'item',
      formatter: (params: any) => {
        return `${params.name}<br/>得分: ${params.value}分`;
      }
    },
    legend: {
      orient: isMobile ? 'horizontal' : 'vertical',
      left: isMobile ? 'center' : 'left',
      top: isMobile ? 'bottom' : 'middle',
      textStyle: {
        fontSize: isMobile ? 10 : 12,
      },
    },
    radar: {
      indicator: [
        { name: '储蓄率', max: 100 },
        { name: '负债控制', max: 100 },
        { name: '净资产', max: 100 },
        { name: '应急基金', max: 100 },
        { name: '投资比例', max: 100 }
      ],
      radius: isMobile ? '60%' : '70%',
      center: isMobile ? ['50%', '45%'] : ['50%', '50%'],
    },
    series: [{
      type: 'radar',
      data: [{
        value: [
          health.scores.savingsScore,
          health.scores.debtScore,
          health.scores.netWorthScore,
          health.scores.emergencyScore,
          health.scores.investmentScore
        ],
        name: '财务健康度',
        itemStyle: {
          color: '#5470c6',
          opacity: 0.7
        },
        areaStyle: {
          color: '#5470c6',
          opacity: 0.2
        }
      }]
    }]
  };
};

/**
 * 财务趋势分析脚本
 */
const healthTrendScript: b.ScriptFunction = (ledger, panel, helpers) => {
  const currencyFormatter = b.createCurrencyFormatter(ledger.ccy);
  const isMobile = b.getDeviceType() === 'mobile';
  
  const months = helpers
    .iterateMonths(ledger.dateFirst, ledger.dateLast)
    .map((m: { month: number; year: number }) => `${m.month}/${m.year}`);
  
  // 计算每个月的财务健康度
  const healthScores: number[] = [];
  const savingsRates: number[] = [];
  const debtRatios: number[] = [];
  
  for (let i = 0; i < months.length; i++) {
    const month = months[i];
    
    // 获取当月数据
    const assets = b.safeGet(panel.queries[0].result[i], 'value.' + ledger.ccy, 0);
    const liabilities = b.safeGet(panel.queries[1].result[i], 'value.' + ledger.ccy, 0);
    const income = Math.abs(b.safeGet(panel.queries[2].result[i], 'value.' + ledger.ccy, 0));
    const expenses = b.safeGet(panel.queries[3].result[i], 'value.' + ledger.ccy, 0);
    
    const savingsRate = income > 0 ? ((income - expenses) / income) * 100 : 0;
    const debtRatio = assets > 0 ? (liabilities / assets) * 100 : 0;
    
    // 简化的健康度计算
    const healthScore = Math.min(100, Math.max(0, 
      savingsRate * 0.6 + (100 - debtRatio) * 0.4
    ));
    
    healthScores.push(healthScore);
    savingsRates.push(savingsRate);
    debtRatios.push(debtRatio);
  }
  
  return {
    tooltip: {
      trigger: 'axis',
      valueFormatter: (val: any) => val ? val.toFixed(1) + '%' : '',
    },
    legend: {
      top: isMobile ? 'bottom' : 'top',
      textStyle: {
        fontSize: isMobile ? 10 : 12,
      },
    },
    grid: {
      left: isMobile ? '5%' : '10%',
      right: isMobile ? '5%' : '10%',
      top: isMobile ? '15%' : '20%',
      bottom: isMobile ? '20%' : '15%',
      containLabel: true,
    },
    xAxis: {
      data: months,
      axisLabel: {
        fontSize: isMobile ? 10 : 12,
        rotate: isMobile ? 45 : 0,
      },
    },
    yAxis: {
      axisLabel: {
        formatter: '{value}%',
        fontSize: isMobile ? 10 : 12,
      },
    },
    series: [
      {
        type: 'line',
        name: '财务健康度',
        smooth: true,
        data: healthScores,
        itemStyle: { color: '#5470c6' },
        lineStyle: { width: 3 },
      },
      {
        type: 'line',
        name: '储蓄率',
        smooth: true,
        data: savingsRates,
        itemStyle: { color: '#3daf46' },
        lineStyle: { width: 2 },
      },
      {
        type: 'line',
        name: '负债率',
        smooth: true,
        data: debtRatios,
        itemStyle: { color: '#af3d3d' },
        lineStyle: { width: 2 },
      }
    ]
  };
};

/**
 * 财务建议脚本
 */
const healthAdviceScript: b.ScriptFunction = (ledger, panel) => {
  const currencyFormatter = b.createCurrencyFormatter(ledger.ccy);
  
  // 获取各项财务数据
  const assets = b.safeGet(panel.queries[0].result[0], 'value.' + ledger.ccy, 0);
  const liabilities = b.safeGet(panel.queries[1].result[0], 'value.' + ledger.ccy, 0);
  const monthlyIncome = Math.abs(b.safeGet(panel.queries[2].result[0], 'value.' + ledger.ccy, 0));
  const monthlyExpenses = b.safeGet(panel.queries[3].result[0], 'value.' + ledger.ccy, 0);
  const emergencyFund = b.safeGet(panel.queries[4].result[0], 'value.' + ledger.ccy, 0);
  const investments = b.safeGet(panel.queries[5].result[0], 'value.' + ledger.ccy, 0);
  
  const investmentRatio = assets > 0 ? investments / assets : 0;
  
  // 计算财务健康度
  const health = calculateFinancialHealth(
    assets, liabilities, monthlyIncome, monthlyExpenses, emergencyFund, investmentRatio
  );
  
  // 生成建议
  const advice: string[] = [];
  
  if (health.scores.savingsScore < 50) {
    advice.push('💡 建议提高储蓄率，目标至少20%');
  }
  
  if (health.scores.debtScore < 60) {
    advice.push('💡 建议减少负债，优先偿还高利率债务');
  }
  
  if (health.scores.emergencyScore < 60) {
    advice.push('💡 建议建立应急基金，目标3-6个月支出');
  }
  
  if (health.scores.investmentScore < 30) {
    advice.push('💡 建议增加投资比例，实现资产增值');
  }
  
  if (health.metrics.netWorth < 0) {
    advice.push('⚠️ 净资产为负，需要制定还债计划');
  }
  
  if (advice.length === 0) {
    advice.push('🎉 财务状况良好，继续保持！');
  }
  
  const adviceHtml = advice.map(item => 
    `<div style="margin: 8px 0; padding: 8px; background: #f5f5f5; border-radius: 4px; font-size: 14px;">${item}</div>`
  ).join('');
  
  return `
    <div style="padding: 15px;">
      <h3 style="margin: 0 0 15px 0; color: #333; font-size: 18px;">财务建议</h3>
      ${adviceHtml}
    </div>
  `;
};

/**
 * 财务健康度仪表盘
 */
export const financialHealthBoard = (
  <b.DashBoard name="财务健康度">
    {/* 财务健康度总览 */}
    <b.Panel
      title="财务健康度总览 🏥"
      width={b.getResponsivePanelSize().width}
      height={b.getResponsivePanelSize().height}
      type="html"
      queries={[
        b.QueryBuilder.assetBalance('^Assets:'),
        b.QueryBuilder.liabilityBalance('^Liabilities:'),
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Income:'`,
          name: 'monthly_income'
        },
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Expenses:' AND NOT 'travel' IN tags`,
          name: 'monthly_expenses'
        },
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Assets:(Bank|AliPay|WechatPay)'`,
          name: 'emergency_fund'
        },
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Assets:(Funds|Investment|Stock)'`,
          name: 'investments'
        }
      ]}
    >
      <b.Script fn={healthOverviewScript} />
    </b.Panel>

    {/* 财务指标雷达图 */}
    <b.Panel
      title="财务指标雷达图 📊"
      width="50%"
      height={b.getDeviceType() === 'mobile' ? '300px' : '400px'}
      type="echarts"
      queries={[
        b.QueryBuilder.assetBalance('^Assets:'),
        b.QueryBuilder.liabilityBalance('^Liabilities:'),
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Income:'`,
          name: 'monthly_income'
        },
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Expenses:' AND NOT 'travel' IN tags`,
          name: 'monthly_expenses'
        },
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Assets:(Bank|AliPay|WechatPay)'`,
          name: 'emergency_fund'
        },
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Assets:(Funds|Investment|Stock)'`,
          name: 'investments'
        }
      ]}
    >
      <b.Script fn={healthRadarScript} />
    </b.Panel>

    {/* 财务趋势分析 */}
    <b.Panel
      title="财务健康度趋势 📈"
      width="50%"
      height={b.getDeviceType() === 'mobile' ? '300px' : '400px'}
      type="echarts"
      queries={[
        {
          bql: `SELECT year, month, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value 
                 WHERE account ~ '^Assets:'
                 GROUP BY year, month`,
          name: 'monthly_assets'
        },
        {
          bql: `SELECT year, month, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value 
                 WHERE account ~ '^Liabilities:'
                 GROUP BY year, month`,
          name: 'monthly_liabilities'
        },
        {
          bql: `SELECT year, month, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value 
                 WHERE account ~ '^Income:'
                 GROUP BY year, month`,
          name: 'monthly_income'
        },
        {
          bql: `SELECT year, month, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value 
                 WHERE account ~ '^Expenses:' AND NOT 'travel' IN tags
                 GROUP BY year, month`,
          name: 'monthly_expenses'
        }
      ]}
    >
      <b.Script fn={healthTrendScript} />
    </b.Panel>

    {/* 财务建议 */}
    <b.Panel
      title="财务建议 💡"
      width="100%"
      height="auto"
      type="html"
      queries={[
        b.QueryBuilder.assetBalance('^Assets:'),
        b.QueryBuilder.liabilityBalance('^Liabilities:'),
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Income:'`,
          name: 'monthly_income'
        },
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Expenses:' AND NOT 'travel' IN tags`,
          name: 'monthly_expenses'
        },
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Assets:(Bank|AliPay|WechatPay)'`,
          name: 'emergency_fund'
        },
        {
          bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value 
                 WHERE account ~ '^Assets:(Funds|Investment|Stock)'`,
          name: 'investments'
        }
      ]}
    >
      <b.Script fn={healthAdviceScript} />
    </b.Panel>
  </b.DashBoard>
);