/** @jsx JSX.h */
import * as b from "../utils.ts";
import { JSX } from "../jsx/jsx-runtime.ts";
import { mainTitle } from "../common.ts";

/**
 * 响应式资产显示脚本
 */
const assetScript: b.ScriptFunction = (ledger, panel) => {
  const currencyFormatter = b.createCurrencyFormatter(ledger.ccy);
  const value = b.safeGet(panel.queries[0].result[0], "value." + ledger.ccy, 0);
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
};

/**
 * 响应式负债显示脚本
 */
const liabilitiesScript: b.ScriptFunction = (ledger, panel) => {
  const currencyFormatter = b.createCurrencyFormatter(ledger.ccy);
  let totalValue = 0;
  const fontSize = b.getResponsiveFontSize(40);
  const isMobile = b.getDeviceType() === 'mobile';

  // 验证查询结果
  if (!panel.queries[0].result || panel.queries[0].result.length === 0) {
    return `
      <div style="
        font-size: ${fontSize}px; 
        font-weight: bold; 
        color: #af3d3d; 
        text-align: center;
        padding: ${isMobile ? '10px' : '5px'};
        line-height: 1.2;
      ">无负债数据</div>
    `;
  }

  for (let row of panel.queries[0].result) {
    // 检查value字段是否存在
    if (!row.value) {
      continue;
    }

    // 获取当前货币的值
    const value = b.safeGet(row.value, ledger.ccy, 0);
    if (value < 0) {
      // 负债为负值
      totalValue += Math.abs(value);
    }
  }

  const totalFmt = currencyFormatter.format(totalValue);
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
};

/**
 * 响应式收支图表脚本
 */
const incomeExpensesScript: b.ScriptFunction = (
  ledger,
  panel,
  helpers,
  window
) => {
  const currencyFormatter = b.createCurrencyFormatter(ledger.ccy);
  const chartConfig = b.getResponsiveChartConfig();
  const isMobile = b.getDeviceType() === 'mobile';
  
  const months = helpers
    .iterateMonths(ledger.dateFirst, ledger.dateLast)
    .map((m: { month: number; year: number }) => `${m.month}/${m.year}`);

  // 按月份分组数据
  const amounts: Record<string, Record<string, number>> = {};
  for (let query of panel.queries) {
    amounts[query.name!] = {};
    for (let row of query.result) {
      const value = b.safeGet(row.value, ledger.ccy, 0);
      amounts[query.name!][`${row.month}/${row.year}`] =
        query.stack === "income" ? -value : value;
    }
  }

  return {
    grid: chartConfig.grid,
    tooltip: {
      ...chartConfig.tooltip,
      valueFormatter: currencyFormatter.format,
    },
    legend: {
      ...chartConfig.legend,
      top: isMobile ? "bottom" : "bottom",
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
        formatter: currencyFormatter.format,
        fontSize: isMobile ? 10 : 12,
      },
    },
    series: panel.queries.map((query) => ({
      type: "bar",
      name: query.name,
      stack: query.stack,
      barWidth: chartConfig.bar.barWidth,
      itemStyle: chartConfig.bar.itemStyle,
      data: months.map((month: string) => amounts[query.name!]?.[month] ?? 0),
    })),
    onClick: (event: any) => {
      const query = panel.queries.find((q) => q.name === event.seriesName);
      if (query?.link) {
        const [month, year] = event.name.split("/");
        const link = query.link.replace(
          "{time}",
          `${year}-${month.padStart(2, "0")}`
        );
        (window as any).open(helpers.urlFor(link));
      }
    },
  };
};

/**
 * 响应式总览仪表盘
 */
export const overViewBoard = (
  <b.DashBoard name="总览">
    {/* 响应式资产面板 */}
    <b.Panel
      title="资产 💰"
      width={b.getResponsivePanelSize().width}
      height={b.getResponsivePanelSize().height}
      link={`../../balance_sheet/`}
      type="html"
      queries={[b.QueryBuilder.assetBalance('^Assets:')]}
    >
      <b.Script fn={assetScript} />
    </b.Panel>

    {/* 响应式负债面板 */}
    <b.Panel
      title="负债 💳"
      width={b.getResponsivePanelSize().width}
      height={b.getResponsivePanelSize().height}
      link={`../../balance_sheet/`}
      type="html"
      queries={[b.QueryBuilder.liabilityBalance('^Liabilities:')]}
    >
      <b.Script fn={liabilitiesScript} />
    </b.Panel>

    {/* 响应式收支图表 */}
    <b.Panel
      type="echarts"
      title="收入/支出 💸"
      height={b.getDeviceType() === 'mobile' ? '300px' : '520px'}
      link={`../../income_statement/`}
      queries={[
        b.QueryBuilder.monthlyIncomeExpense('^Income:', "收入", `../../account/Income/?time={time}`),
        b.QueryBuilder.monthlyExpenseExcludeTravel('^Expenses:House:', "房租", `../../account/Expenses:House/?filter=-#travel&time={time}`),
        b.QueryBuilder.monthlyExpenseExcludeTravel('^Expenses:Food:', "餐饮", `../../account/Expenses:Food/?filter=-#travel&time={time}`),
        b.QueryBuilder.monthlyExpenseExcludeTravel('^Expenses:Subscribe:', "订阅", `../../account/Expenses:Subscribe/?filter=-#travel&time={time}`),
        b.QueryBuilder.monthlyExpenseExcludeTravel('^Expenses:Hobby:', "兴趣爱好", `../../account/Expenses:Hobby/?filter=-#travel&time={time}`),
        b.QueryBuilder.monthlyTravelExpense('^Expenses:', "旅行", `../../account/Expenses/?filter=#travel&time={time}`),
        {
          name: "其他",
          stack: "expenses",
          bql: `SELECT year, month, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value
                 WHERE account ~ '^Expenses:' 
                   AND NOT account ~ '^Expenses:(House|Food|Subscribe|Hobby):'
                   AND NOT 'travel' IN tags
                 GROUP BY year, month`,
          link: `../../account/Expenses/?filter=all(-account:"^Expenses:(House|Food|Subscribe|Hobby)") -#travel&time={time}`,
        },
      ]}
    >
      <b.Script fn={incomeExpensesScript} />
    </b.Panel>
  </b.DashBoard>
);