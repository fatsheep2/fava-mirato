/** @jsx JSX.h */
import * as b from "./utils.ts";
import { JSX } from "./jsx/jsx-runtime.ts";

/**
 * 响应式货币显示面板组件
 */
export const CurrencyPanel = ({ 
  title, 
  value, 
  color = "#3daf46", 
  link 
}: {
  title: string;
  value: number;
  color?: string;
  link?: string;
}) => {
  const panelSize = b.getResponsivePanelSize();
  
  return (
    <b.Panel
      title={title}
      width={panelSize.width}
      height={panelSize.height}
      link={link}
      type="html"
      queries={[
        {
          bql: `SELECT ${value} AS value`,
        },
      ]}
    >
      <b.Script
        fn={(ledger) => {
          const currencyFormatter = b.createCurrencyFormatter(ledger.ccy);
          const valueFmt = currencyFormatter.format(value);
          const fontSize = b.getResponsiveFontSize(40);
          const isMobile = b.getDeviceType() === 'mobile';
          
          return `
            <div style="
              font-size: ${fontSize}px; 
              font-weight: bold; 
              color: ${color}; 
              text-align: center;
              padding: ${isMobile ? '10px' : '5px'};
              line-height: 1.2;
            ">${valueFmt}</div>
          `;
        }}
      />
    </b.Panel>
  );
};

/**
 * 响应式资产面板组件
 */
export const AssetPanel = ({ link }: { link?: string }) => {
  const panelSize = b.getResponsivePanelSize();
  
  return (
    <b.Panel
      title="资产 💰"
      width={panelSize.width}
      height={panelSize.height}
      link={link || `../../balance_sheet/`}
      type="html"
      queries={[b.QueryBuilder.assetBalance('^Assets:')]}
    >
      <b.Script
        fn={(ledger, panel) => {
          const currencyFormatter = b.createCurrencyFormatter(ledger.ccy);
          const value = b.safeGet(panel.queries[0].result[0], 'value.' + ledger.ccy, 0);
          const valueFmt = currencyFormatter.format(value);
          const fontSize = b.getResponsiveFontSize(40);
          const isMobile = b.getDeviceType() === 'mobile';
          
          return `
            <div style="
              font-size: ${fontSize}px; 
              font-weight: bold; 
              color: #3daf46; 
              text-align: center;
              padding: ${isMobile ? '10px' : '5px'};
              line-height: 1.2;
            ">${valueFmt}</div>
          `;
        }}
      />
    </b.Panel>
  );
};

/**
 * 响应式负债面板组件
 */
export const LiabilityPanel = ({ link }: { link?: string }) => {
  const panelSize = b.getResponsivePanelSize();
  
  return (
    <b.Panel
      title="负债 💳"
      width={panelSize.width}
      height={panelSize.height}
      link={link || `../../balance_sheet/`}
      type="html"
      queries={[b.QueryBuilder.liabilityBalance('^Liabilities:')]}
    >
      <b.Script
        fn={(ledger, panel) => {
          const currencyFormatter = b.createCurrencyFormatter(ledger.ccy);
          let totalValue = 0;
          
          if (!b.validateQueryResult(panel.queries[0].result, ['value'])) {
            const fontSize = b.getResponsiveFontSize(40);
            const isMobile = b.getDeviceType() === 'mobile';
            return `
              <div style="
                font-size: ${fontSize}px; 
                font-weight: bold; 
                color: #af3d3d; 
                text-align: center;
                padding: ${isMobile ? '10px' : '5px'};
                line-height: 1.2;
              ">数据错误</div>
            `;
          }
          
          for (let row of panel.queries[0].result) {
            const value = b.safeGet(row.value, ledger.ccy, 0);
            if (value < 0) {
              totalValue += Math.abs(value);
            }
          }
          
          const totalFmt = currencyFormatter.format(totalValue);
          const fontSize = b.getResponsiveFontSize(40);
          const isMobile = b.getDeviceType() === 'mobile';
          
          return `
            <div style="
              font-size: ${fontSize}px; 
              font-weight: bold; 
              color: #af3d3d; 
              text-align: center;
              padding: ${isMobile ? '10px' : '5px'};
              line-height: 1.2;
            ">${totalFmt}</div>
          `;
        }}
      />
    </b.Panel>
  );
};

/**
 * 响应式标准ECharts图表组件
 */
export const StandardChart = ({ 
  title, 
  height = "400px", 
  link, 
  queries, 
  script 
}: {
  title: string;
  height?: string;
  link?: string;
  queries: any[];
  script: b.ScriptFunction;
}) => {
  const device = b.getDeviceType();
  const isMobile = device === 'mobile';
  const responsiveHeight = isMobile ? '300px' : height;
  
  return (
    <b.Panel
      title={title}
      type="echarts"
      height={responsiveHeight}
      link={link}
      queries={queries}
    >
      <b.Script fn={script} />
    </b.Panel>
  );
};

/**
 * 创建标准查询 - 使用查询构建器
 */
export const createStandardQuery = (
  bql: string, 
  name?: string, 
  stack?: string, 
  link?: string
) => ({
  bql,
  name,
  stack,
  link
});

/**
 * 创建收入查询 - 使用查询构建器
 */
export const createIncomeQuery = (accountPattern: string, name: string, link?: string) =>
  b.QueryBuilder.monthlyIncomeExpense(accountPattern, name, link);

/**
 * 创建支出查询 - 使用查询构建器
 */
export const createExpenseQuery = (accountPattern: string, name: string, link?: string) =>
  b.QueryBuilder.monthlyExpenseExcludeTravel(accountPattern, name, link);

/**
 * 创建旅行支出查询 - 使用查询构建器
 */
export const createTravelQuery = (accountPattern: string, name: string, link?: string) =>
  b.QueryBuilder.monthlyTravelExpense(accountPattern, name, link); 