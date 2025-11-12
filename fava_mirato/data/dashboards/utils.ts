// 简化的类型定义 - 财务数据不需要过度复杂的类型体操
interface Query {
  bql: string;
  name?: string;
  stack?: string;
  link?: string;
}

interface Panel {
  title: string;
  width?: string;
  height?: string;
  link?: string;
  queries: Query[];
  type: "html" | "echarts" | "d3_sankey" | "jinja2";
  script?: string;
  template?: string;
}

interface Dashboard {
  name: string;
  panels: Panel[];
}

interface DashboardConfig {
  dashboards: Dashboard[];
}

// 添加新的类型定义
interface LedgerData {
  ccy: string;
  dateFirst: string;
  dateLast: string;
  commodities?: Record<string, any>;
}

interface QueryResult {
  [key: string]: any;
}

interface PanelData {
  queries: Array<{
    name?: string;
    stack?: string;
    link?: string;
    result: QueryResult[];
    [key: string]: any;
  }>;
  [key: string]: any;
}

interface Helpers {
  iterateMonths: (dateFirst: string, dateLast: string) => Array<{ month: number; year: number }>;
  iterateYears: (dateFirst: string, dateLast: string) => number[];
  buildAccountTree: (rows: QueryResult[], valueFn: (row: QueryResult) => number, nameFn?: (parts: string[], i: number) => string) => any;
  urlFor: (url: string) => string;
}

interface WindowGlobal {
  open: (url: string) => void;
  screen: { width: number };
  location: { href: string };
}

/**
 * 仪表盘容器组件 - 简化版本
 */
export function DashBoards(props: { children?: Dashboard[] }): DashboardConfig {
  return { dashboards: props.children ?? [] };
}

/**
 * 仪表盘组件 - 简化版本
 */
export function DashBoard(props: { name: string; children?: Panel[] }): Dashboard {
  return {
    name: props.name,
    panels: props.children ?? [],
  };
}

/**
 * 面板组件 - 简化版本
 */
export function Panel(props: {
  title: string;
  width?: string;
  height?: string;
  link?: string;
  queries: Query[];
  type: "html" | "echarts" | "d3_sankey" | "jinja2";
  children?: string[];
  template?: string;
}): Panel {
  const panel: Panel = {
    title: props.title,
    queries: props.queries,
    type: props.type,
  };
  
  if (props.width) panel.width = props.width;
  if (props.height) panel.height = props.height;
  if (props.link) panel.link = props.link;
  
  if (props.type === "jinja2") {
    panel.template = props.template || (props.children ?? []).join("");
  } else {
    panel.script = (props.children ?? []).join("");
  }
  
  return panel;
}

/**
 * 获取函数体内容
 */
const getFunctionBody = (fn: any): string | null => {
  const fnStr = fn.toString();
  if (fnStr.startsWith("function")) {
    return fnStr.replace(/^function\s*\S+\s*\([^)]*\)\s*\{|\}$/g, "");
  }
  const matches = fnStr.match(
    /^(?:\s*\(?(?:\s*\w*\s*,?\s*)*\)?\s*?=>\s*){?([\s\S]*)}?$/,
  );
  if (!matches) {
    return null;
  }

  const firstPass = matches[1];

  // 处理最后一个 '}' 因为正则表达式无法正确处理
  const secondPass = (firstPass.match(/{/g) || []).length ===
      (firstPass.match(/}/g) || []).length - 1
    ? firstPass.slice(0, firstPass.lastIndexOf("}"))
    : firstPass;

  return secondPass;
};

/**
 * 查询构建器 - 消除重复的 BQL 模式
 */
export class QueryBuilder {
  /**
   * 创建月度收支查询
   */
  static monthlyIncomeExpense(accountPattern: string, name: string, link?: string): Query {
    return {
      bql: `SELECT year, month, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value
             WHERE account ~ '${accountPattern}'
             GROUP BY year, month`,
      name,
      stack: accountPattern.startsWith('^Income:') ? 'income' : 'expenses',
      link
    };
  }

  /**
   * 创建排除旅行的支出查询
   */
  static monthlyExpenseExcludeTravel(accountPattern: string, name: string, link?: string): Query {
    return {
      bql: `SELECT year, month, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value
             WHERE account ~ '${accountPattern}' AND NOT 'travel' IN tags
             GROUP BY year, month`,
      name,
      stack: 'expenses',
      link
    };
  }

  /**
   * 创建旅行支出查询
   */
  static monthlyTravelExpense(accountPattern: string, name: string, link?: string): Query {
    return {
      bql: `SELECT year, month, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value
             WHERE account ~ '${accountPattern}' AND ('travel' IN tags OR account ~ '^Expenses:.*Travel')
             GROUP BY year, month`,
      name,
      stack: 'expenses',
      link
    };
  }

  /**
   * 创建资产查询
   */
  static assetBalance(accountPattern: string): Query {
    return {
      bql: `SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value WHERE account ~ '${accountPattern}'`
    };
  }

  /**
   * 创建负债查询
   */
  static liabilityBalance(accountPattern: string): Query {
    return {
      bql: `SELECT currency, CONVERT(SUM(position), '{{ledger.ccy}}') AS value WHERE account ~ '${accountPattern}' GROUP BY currency`
    };
  }
}

/**
 * 货币转换函数
 * 支持多币种转换到目标币种
 */
export const convertCurrency = (
  amountPart: string,
  currencies: string[],
  datePart?: string,
): string => {
  let r = amountPart;
  for (const currency of currencies) {
    r = `CONVERT(${r}, '${currency}'`;
    if (datePart) {
      r = `${r}, ${datePart})`;
    } else {
      r = `${r})`;
    }
  }
  return r;
};

/**
 * 响应式断点系统
 */
export const BREAKPOINTS = {
  mobile: 768,
  tablet: 1024,
  desktop: 1200,
} as const;

/**
 * 检测设备类型
 */
export const getDeviceType = (): 'mobile' | 'tablet' | 'desktop' => {
  if (typeof window === 'undefined') return 'desktop';
  
  const width = window.screen.width;
  if (width < BREAKPOINTS.mobile) return 'mobile';
  if (width < BREAKPOINTS.tablet) return 'tablet';
  return 'desktop';
};

/**
 * 响应式字体大小
 */
export const getResponsiveFontSize = (baseSize: number): number => {
  const device = getDeviceType();
  switch (device) {
    case 'mobile': return Math.max(baseSize * 0.6, 12);
    case 'tablet': return Math.max(baseSize * 0.8, 16);
    case 'desktop': return baseSize;
    default: return baseSize;
  }
};

/**
 * 响应式面板尺寸
 */
export const getResponsivePanelSize = (): {
  width: string;
  height: string;
  isMobile: boolean;
} => {
  const device = getDeviceType();
  switch (device) {
    case 'mobile':
      return { width: '100%', height: 'auto', isMobile: true };
    case 'tablet':
      return { width: '50%', height: 'auto', isMobile: false };
    case 'desktop':
      return { width: '50%', height: '80px', isMobile: false };
    default:
      return { width: '50%', height: '80px', isMobile: false };
  }
};

/**
 * 创建货币格式化器
 */
export const createCurrencyFormatter = (currency: string): CurrencyFormatter => {
  return new Intl.NumberFormat(undefined, {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  });
};

/**
 * 账户名称映射表
 */
const ACCOUNT_NAME_MAP: AccountNameMap = {
  'Salary': '工资',
  'Bonus': '奖金',
  'Investment': '投资',
  'Food': '餐饮',
  'Transport': '交通',
  'Shopping': '购物',
  'Entertainment': '娱乐',
  'Travel': '旅行',
  'Medical': '医疗',
  'Education': '教育',
  'Housing': '住房',
  'House': '住房',
  'Utilities': '水电费',
  'Insurance': '保险',
  'Tax': '税费',
  'Subscribe': '订阅',
  'Hobby': '兴趣爱好',
  'Life': '生活',
  'Income': '收入',
  'Expenses': '支出',
  'Assets': '资产',
  'Liabilities': '负债',
  'Equity': '权益'
};

/**
 * 获取账户显示名称
 */
export const getAccountDisplayName = (account: string): string => {
  const parts = account.split(':');
  const lastPart = parts[parts.length - 1];
  return ACCOUNT_NAME_MAP[lastPart] || lastPart;
};

/**
 * 脚本函数类型定义
 */
export type ScriptFunction<T extends IBaseQueryType = IBaseQueryType> = (
  ledger: LedgerData,
  panel: PanelData,
  helpers: Helpers,
  window: WindowGlobal,
) => string | object;

/**
 * 脚本组件 - 包含必要的工具函数
 */
export function Script(props: { fn: ScriptFunction }): string {
  const body = getFunctionBody(props.fn);
  if (!body) return "";
  
  // 工具函数定义
  const toolFunctions = `
    // 工具函数定义
    const createCurrencyFormatter = (currency) => new Intl.NumberFormat(undefined, {
      style: "currency",
      currency,
      maximumFractionDigits: 0,
    });
    
    const safeGet = (obj, path, defaultValue = null) => {
      return path.split('.').reduce((current, key) => {
        return current && current[key] !== undefined ? current[key] : defaultValue;
      }, obj);
    };
    
    const validateQueryResult = (result, expectedFields) => {
      if (!Array.isArray(result)) {
        console.warn("查询结果不是数组");
        return false;
      }
      if (result.length === 0) {
        console.warn("查询结果为空");
        return false;
      }
      const firstRow = result[0];
      for (const field of expectedFields) {
        if (!(field in firstRow)) {
          console.warn(\`查询结果缺少字段: \${field}\`);
          return false;
        }
      }
      return true;
    };
    
    const getDeviceType = () => {
      if (typeof window === 'undefined') return 'desktop';
      const width = window.screen.width;
      if (width < 768) return 'mobile';
      if (width < 1024) return 'tablet';
      return 'desktop';
    };
    
    const getResponsiveFontSize = (baseSize) => {
      const device = getDeviceType();
      switch (device) {
        case 'mobile': return Math.max(baseSize * 0.6, 12);
        case 'tablet': return Math.max(baseSize * 0.8, 16);
        case 'desktop': return baseSize;
        default: return baseSize;
      }
    };
    
    const getResponsiveChartConfig = () => {
      const device = getDeviceType();
      const isMobile = device === 'mobile';
      return {
        grid: {
          left: isMobile ? '5%' : '10%',
          right: isMobile ? '5%' : '10%',
          top: isMobile ? '10%' : '15%',
          bottom: isMobile ? '15%' : '10%',
          containLabel: true,
        },
        legend: {
          orient: isMobile ? 'horizontal' : 'vertical',
          left: isMobile ? 'center' : 'left',
          top: isMobile ? 'bottom' : 'middle',
          textStyle: { fontSize: isMobile ? 12 : 14 },
        },
        tooltip: {
          trigger: 'item',
          textStyle: { fontSize: isMobile ? 12 : 14 },
        },
        pie: {
          radius: isMobile ? ['30%', '60%'] : ['40%', '70%'],
          center: isMobile ? ['50%', '45%'] : ['50%', '50%'],
        },
        bar: {
          barWidth: isMobile ? '60%' : '80%',
          itemStyle: { borderRadius: isMobile ? 2 : 4 },
        }
      };
    };
    
    const calculateFinancialHealth = (
      assets, liabilities, monthlyIncome, monthlyExpenses, emergencyFund, investmentRatio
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
  `;
  
  // 处理函数体，替换对b的引用
  const processedBody = body
    .replace(/b\.createCurrencyFormatter/g, 'createCurrencyFormatter')
    .replace(/b\.safeGet/g, 'safeGet')
    .replace(/b\.validateQueryResult/g, 'validateQueryResult')
    .replace(/b\.getDeviceType/g, 'getDeviceType')
    .replace(/b\.getResponsiveFontSize/g, 'getResponsiveFontSize')
    .replace(/b\.getResponsiveChartConfig/g, 'getResponsiveChartConfig');
  
  return (toolFunctions + processedBody).trim();
}

/**
 * 数据验证工具
 */
export const validateQueryResult = (result: any[], expectedFields: string[]): boolean => {
  if (!Array.isArray(result)) {
    console.warn("查询结果不是数组");
    return false;
  }
  
  if (result.length === 0) {
    console.warn("查询结果为空");
    return false;
  }
  
  const firstRow = result[0];
  for (const field of expectedFields) {
    if (!(field in firstRow)) {
      console.warn(`查询结果缺少字段: ${field}`);
      return false;
    }
  }
  
  return true;
};

/**
 * 安全的数据访问工具
 */
export const safeGet = (obj: any, path: string, defaultValue: any = null): any => {
  return path.split('.').reduce((current, key) => {
    return current && current[key] !== undefined ? current[key] : defaultValue;
  }, obj);
};

/**
 * 响应式图表配置
 */
export const getResponsiveChartConfig = () => {
  const device = getDeviceType();
  const isMobile = device === 'mobile';
  
  return {
    // 基础配置
    grid: {
      left: isMobile ? '5%' : '10%',
      right: isMobile ? '5%' : '10%',
      top: isMobile ? '10%' : '15%',
      bottom: isMobile ? '15%' : '10%',
      containLabel: true,
    },
    
    // 图例配置
    legend: {
      orient: isMobile ? 'horizontal' : 'vertical',
      left: isMobile ? 'center' : 'left',
      top: isMobile ? 'bottom' : 'middle',
      textStyle: {
        fontSize: isMobile ? 12 : 14,
      },
    },
    
    // 工具提示配置
    tooltip: {
      trigger: 'item',
      textStyle: {
        fontSize: isMobile ? 12 : 14,
      },
      formatter: (params: any) => {
        const device = getDeviceType();
        if (device === 'mobile') {
          return `${params.name}<br/>${params.value}`;
        }
        return `${params.marker} ${params.name}<br/>${params.value}`;
      },
    },
    
    // 饼图配置
    pie: {
      radius: isMobile ? ['30%', '60%'] : ['40%', '70%'],
      center: isMobile ? ['50%', '45%'] : ['50%', '50%'],
      label: {
        show: !isMobile,
        fontSize: isMobile ? 10 : 12,
      },
    },
    
    // 柱状图配置
    bar: {
      barWidth: isMobile ? '60%' : '80%',
      itemStyle: {
        borderRadius: isMobile ? 2 : 4,
      },
    },
    
    // 折线图配置
    line: {
      symbolSize: isMobile ? 4 : 6,
      lineWidth: isMobile ? 2 : 3,
    },
  };
};