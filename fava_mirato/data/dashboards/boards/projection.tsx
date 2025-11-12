/** @jsx JSX.h */
import * as b from "../utils.ts";
import { JSX } from "../jsx/jsx-runtime.ts";
import { mainTitle } from "../common.ts";

/**
 * 净资产预测脚本
 */
const projectionScript: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormat = b.createCurrencyFormatter(ledger.ccy);
  const projectYears = 2; // 预测年数

  // 验证查询结果
  if (
    !b.validateQueryResult(panel.queries[0].result, ["value", "year", "month"]) ||
    !b.validateQueryResult(panel.queries[1].result, ["value", "year", "month"])
  ) {
    console.warn("预测查询结果格式错误");
    return {};
  }

  // 按月份分组数据
  const amounts: Record<string, any> = {};
  const amountsEx: Record<string, any> = {};

  for (const row of panel.queries[0].result) {
    amounts[`${row.month}/${row.year}`] = b.safeGet(row.value, ledger.ccy, 0);
  }
  for (const row of panel.queries[1].result) {
    amountsEx[`${row.month}/${row.year}`] = b.safeGet(row.value, ledger.ccy, 0);
  }

  const results = panel.queries[0].result;
  const resultsEx = panel.queries[1].result;

  if (results.length === 0 || resultsEx.length === 0) {
    console.warn("预测数据不足");
    return {};
  }

  const finalAmount = b.safeGet(results[results.length - 1].value, ledger.ccy, 0);
  const dateFirst = new Date(resultsEx[0].year, resultsEx[0].month - 1, 1);
  const dateLast = new Date(new Date(resultsEx[resultsEx.length - 1].year, resultsEx[resultsEx.length - 1].month, 1).getTime() - 1);

  const days = (dateLast.getTime() - dateFirst.getTime()) / (1000 * 60 * 60 * 24) + 1;
  const totalDiff = b.safeGet(resultsEx[resultsEx.length - 1].value, ledger.ccy, 0) - b.safeGet(resultsEx[0].value, ledger.ccy, 0);
  const monthlyDiff = (totalDiff / days) * (365 / 12);

  const dateLastYear = dateLast.getFullYear();
  const dateLastMonth = dateLast.getMonth() + 1;
  const dateFirstStr = `${dateFirst.getFullYear()}-${(dateFirst.getMonth() + 1).toString().padStart(2, "0")}-01`;
  const dateProjectUntilStr = `${dateLastYear + projectYears}-${dateLastMonth.toString().padStart(2, "0")}-01`;

  const months = helpers
    .iterateMonths(dateFirstStr, dateProjectUntilStr)
    .map((m: { month: number; year: number }) => `${m.month}/${m.year}`);

  const lastMonthIdx = months.findIndex(
    (m: string) => m === `${dateLastMonth}/${dateLastYear}`
  );

  // 计算预测数据
  const projection: Record<string, any> = {};
  let sum = finalAmount;
  for (let i = lastMonthIdx; i < months.length; i++) {
    projection[months[i]] = sum;
    sum += monthlyDiff;
  }

  return {
    tooltip: {
      trigger: "axis",
      valueFormatter: (val: any) => (val ? currencyFormat.format(val) : ""),
    },
    legend: {
      top: "bottom",
    },
    xAxis: {
      data: months,
    },
    yAxis: {
      axisLabel: {
        formatter: currencyFormat.format,
      },
    },
    series: [
      {
        type: "line",
        name: "净资产",
        smooth: true,
        connectNulls: true,
        showSymbol: false,
        data: months.map((month: string) => amounts[month]),
      },
      {
        type: "line",
        name: "排除一次性交易",
        smooth: true,
        connectNulls: true,
        showSymbol: false,
        data: months.map((month: string) => amountsEx[month]),
      },
      {
        type: "line",
        name: "预测",
        lineStyle: {
          type: "dashed",
        },
        showSymbol: false,
        data: months.map((month: string) => projection[month]),
      },
    ],
    onClick: (event: any) => {
      if (event.seriesName === "预测") return;
      const [month, year] = event.name.split("/");
      const link = panel.queries[0].link
        ?.replaceAll("#", "%23")
        ?.replace("{time}", `${year}-${month.padStart(2, "0")}`);
      if (link) {
        (window as any).open(helpers.urlFor(link));
      }
    },
  };
};

/**
 * 预测仪表盘
 */
export const projection = (
  <b.DashBoard name="预测">
    <b.Panel
      type="echarts"
      title="净资产预测"
      link={`../../income_statement/`}
      queries={[
        {
          bql: String.raw`
            SELECT year, month,
            ${
              b.convertCurrency(
                "LAST(balance)",
                ["USD", "HKD", "CNY"],
                "DATE_TRUNC('month', FIRST(date)) + INTERVAL('1 month') - INTERVAL('1 day')"
              )
            } AS value
            WHERE account_sortkey(account) ~ '^[01]'
            GROUP BY year, month
            ORDER BY year, month
          `,
          link: `../../balance_sheet/?time={time}`,
        },
        {
          bql: String.raw`
            SELECT year, month,
            ${
              b.convertCurrency(
                "LAST(balance)",
                ["USD", "HKD", "CNY"],
                "DATE_TRUNC('month', FIRST(date)) + INTERVAL('1 month') - INTERVAL('1 day')"
              )
            } AS value
            WHERE
              account_sortkey(account) ~ '^[01]' 
              AND NOT 'wedding' IN tags 
              AND NOT 'weddinggift' IN tags 
              AND NOT account ~ '.*Onetime.*'
            GROUP BY year, month
            ORDER BY year, month
          `,
        },
      ]}
    >
      <b.Script fn={projectionScript} />
    </b.Panel>
  </b.DashBoard>
);
