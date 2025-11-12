/** @jsx JSX.h */
import * as b from "../utils.ts";
import { JSX } from "../jsx/jsx-runtime.ts";
import { mainTitle } from "../common.ts";
import { convertCurrency } from "../utils.ts";

const assetScript: b.ScriptFunction = (ledger, panel) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });

  const data = panel.queries[0].result
    .filter((row: any) => row.market_value && row.market_value[ledger.ccy])
    .map((row: any) => {
      // 从查询结果中获取货币信息
      const currency = row.currency;
      const assetName = ledger.commodities?.[currency]?.meta?.name || 
                       ledger.commodities?.[currency]?.meta?.display_name || 
                       currency || 'Unknown';
      return {
        name: assetName,
        value: row.market_value[ledger.ccy],
        currency: currency
      };
    });

  // 定义颜色数组，确保不同资产有不同颜色
  const colors = [
    '#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de',
    '#3ba272', '#fc8452', '#9a60b4', '#ea7ccc', '#ff9f7f',
    '#ffdb5c', '#37a2ff', '#32c5e9', '#67e0e3', '#9fe6b8'
  ];

  return {
    tooltip: {
      formatter: (params: any) =>
        `${params.marker} ${params.name} (${params.data.currency}) <span style="padding-left: 15px; font-weight: bold;">${
          currencyFormatter.format(
            params.value,
          )
        }</span> (${params.percent.toFixed(0)}%)`,
    },
    color: colors,
    series: [
      {
        type: "pie",
        data,
        radius: ['40%', '70%'],
        avoidLabelOverlap: false,
        label: {
          show: true,
          formatter: '{b}: {d}%'
        },
        emphasis: {
          label: {
            show: true,
            fontSize: '14',
            fontWeight: 'bold'
          }
        }
      },
    ],
  };
};

const netWorth: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });
  const months = helpers
    .iterateMonths(ledger.dateFirst, ledger.dateLast)
    .map((m: { month: number; year: number }) => `${m.month}/${m.year}`);
  const amounts: Record<string, any> = {};

  // the beancount query only returns months where there was at least one matching transaction, therefore we group by month
  for (const row of panel.queries[0].result) {
    amounts[`${row.month}/${row.year}`] = row.value[ledger.ccy];
  }

  return {
    tooltip: {
      valueFormatter: currencyFormatter.format,
    },
    xAxis: {
      data: months,
    },
    yAxis: {
      axisLabel: {
        formatter: currencyFormatter.format,
      },
    },
    series: [
      {
        type: "line",
        smooth: true,
        connectNulls: true,
        data: months.map((month: string) => amounts[month]),
      },
    ],
    onClick: (event: any) => {
      const [month, year] = event.name.split("/");
      const link = panel.queries[0].link?.replaceAll("#", "%23")?.replace("{time}", `${year}-${month.padStart(2, "0")}`);
      if (link) {
        (window as any).open(link);
      }
    },
  };
};

const portfolio: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });
  const months = helpers
    .iterateMonths(ledger.dateFirst, ledger.dateLast)
    .map((m: { month: number; year: number }) => `${m.month}/${m.year}`);
  const amounts: Record<string, any> = {};

  // the beancount query only returns months where there was at least one matching transaction, therefore we group by month
  for (let row of panel.queries[0].result) {
    amounts[`${row.month}/${row.year}`] = {
      market_value: row.market_value[ledger.ccy],
      book_value: row.book_value[ledger.ccy],
    };
  }

  return {
    tooltip: {
      trigger: "axis",
      valueFormatter: currencyFormatter.format,
    },
    legend: {
      top: "bottom",
    },
    xAxis: {
      data: months,
    },
    yAxis: {
      axisLabel: {
        formatter: currencyFormatter.format,
      },
    },
    series: [
      {
        type: "line",
        name: "市值",
        smooth: true,
        connectNulls: true,
        data: months.map((month: string) => amounts[month]?.market_value),
      },
      {
        type: "line",
        name: "成本",
        smooth: true,
        connectNulls: true,
        data: months.map((month: string) => amounts[month]?.book_value),
      },
    ],
    onClick: (event: any) => {
      const [month, year] = event.name.split("/");
      const link = panel.queries[0].link?.replaceAll("#", "%23")?.replace("{time}", `${year}-${month.padStart(2, "0")}`);
      if (link) {
        (window as any).open(link);
      }
    },
  };
};

const portfolioGain: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });
  const months = helpers
    .iterateMonths(ledger.dateFirst, ledger.dateLast)
    .map((m: { month: number; year: number }) => `${m.month}/${m.year}`);
  const amounts: Record<string, any> = {};

  // the beancount query only returns months where there was at least one matching transaction, therefore we group by month
  for (let row of panel.queries[0].result) {
    amounts[`${row.month}/${row.year}`] = row.market_value[ledger.ccy] - row.book_value[ledger.ccy];
  }

  return {
    tooltip: {
      valueFormatter: currencyFormatter.format,
    },
    xAxis: {
      data: months,
    },
    yAxis: {
      axisLabel: {
        formatter: currencyFormatter.format,
      },
    },
    series: [
      {
        type: "line",
        smooth: true,
        connectNulls: true,
        data: months.map((month: string) => amounts[month]),
      },
    ],
  };
};

const assetClasses: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 2,
  });

  let totalValue = 0;
  const assetClasses: Record<string, any> = {};
  for (const row of panel.queries[0].result) {
    if (!row.market_value[ledger.ccy]) continue;

    const ccy = Object.keys(row.units)[0];
    if (ccy === "CNY") {
      continue;
    }

    const value = row.market_value[ledger.ccy];
    const assetName = ledger.commodities?.[ccy]?.meta?.name ?? ccy;
    const assetClass = ledger.commodities?.[ccy]?.meta?.asset_class ?? "未知类别";
    if (!(assetClass in assetClasses)) {
      assetClasses[assetClass] = { name: assetClass, children: [] };
    }
    assetClasses[assetClass].children.push({ name: assetName, value });
    totalValue += value;
  }

  for (let i = 1; i < panel.queries.length; i++) {
    const query = panel.queries[i];
    const assetClass = query.name || "未知类别";
    for (const row of query.result) {
      if (!row.market_value[ledger.ccy]) continue;
      const ccy = Object.keys(row.units)[0];

      const value = row.market_value[ledger.ccy];

      const assetName = ledger.commodities?.[ccy]?.meta?.name ?? ccy;
      if (!(assetClass in assetClasses)) {
        assetClasses[assetClass] = { name: assetClass, children: [] };
      }
      assetClasses[assetClass].children.push({ name: assetName, value });
      totalValue += value;
    }
  }

  return {
    tooltip: {
      formatter: (params: any) =>
        `${params.marker} ${params.name} <span style="padding-left: 15px; font-weight: bold;">${
          currencyFormatter.format(
            params.value,
          )
        }</span> (${((params.value / totalValue) * 100).toFixed(0)}%)`,
    },
    legend: {
      orient: "vertical",
      left: "left",
    },
    series: [
      {
        type: "sunburst",
        label: {
          show: true,
        },
        levels: [
          {},
          { label: { show: true }, minAngle: 20 },
          { label: { show: true, minAngle: 15 } },
        ],
        data: Object.values(assetClasses),
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: "rgba(0, 0, 0, 0.5)",
          },
        },
      },
    ],
  };
};

export const assetBoard = (
  <b.DashBoard name="资产">
    <b.Panel
      type="echarts"
      title="资产分布 🏦"
      width="50%"
      link={`../../balance_sheet/`}
      queries={[
        {
          bql: String.raw`
            SELECT currency, CONVERT(SUM(position), '{{ledger.ccy}}') as market_value
            WHERE account ~ '^Assets:'
            GROUP BY currency
            ORDER BY market_value
          `,
          link: `../../account/{account}/?time={time}`,
        },
      ]}
    >
      <b.Script fn={assetScript} />
    </b.Panel>

    <b.Panel
      type="echarts"
      title="净资产 💰"
      width="50%"
      link={`../../income_statement/`}
      queries={[
        {
          bql: String.raw`
            SELECT year, month,
            CONVERT(LAST(balance), '{{ledger.ccy}}', DATE_TRUNC('month', FIRST(date)) + INTERVAL('1 month') - INTERVAL('1 day')) AS value
            WHERE account_sortkey(account) ~ '^[01]'
            GROUP BY year, month
          `,
        },
      ]}
    >
      <b.Script fn={netWorth} />
    </b.Panel>

    <b.Panel
      type="echarts"
      title="投资组合 📈"
      width="50%"
      link={`../../balance_sheet/?time={time}`}
      queries={[
        {
          bql: String.raw`
            SELECT year, month,
            ${
              convertCurrency(
                "LAST(balance)",
                ["USD", "HKD", "CNY"],
                "DATE_TRUNC('month', FIRST(date)) + INTERVAL('1 month') - INTERVAL('1 day')",
              )
            } AS market_value,
            ${
              convertCurrency(
                "COST(LAST(balance))",
                ["USD", "HKD", "CNY"],
                "DATE_TRUNC('month', FIRST(date)) + INTERVAL('1 month') - INTERVAL('1 day')",
              )
            } AS book_value
            WHERE account ~ '^Assets:' AND currency != '{{ledger.ccy}}'
            GROUP BY year, month
          `,
        },
      ]}
    >
      <b.Script fn={portfolioGain} />
    </b.Panel>

    <b.Panel
      type="echarts"
      title="投资收益 ✨"
      width="50%"
      link={`../../balance_sheet/?time={time}`}
      queries={[
        {
          bql: String.raw`
            SELECT year, month,
            ${
              convertCurrency(
                "LAST(balance)",
                ["USD", "HKD", "CNY"],
                "DATE_TRUNC('month', FIRST(date)) + INTERVAL('1 month') - INTERVAL('1 day')",
              )
            } AS market_value,
            ${
              convertCurrency(
                "COST(LAST(balance))",
                ["USD", "HKD", "CNY"],
                "DATE_TRUNC('month', FIRST(date)) + INTERVAL('1 month') - INTERVAL('1 day')",
              )
            } AS book_value
            WHERE account ~ '^Assets:' AND currency != '{{ledger.ccy}}'
            GROUP BY year, month
          `,
        },
      ]}
    >
      <b.Script fn={portfolioGain} />
    </b.Panel>

    <b.Panel
      type="echarts"
      title="资产类别 🏦"
      height="600px"
      width="1000px"
      link={`../../balance_sheet/?time={time}`}
      queries={[
        {
          bql: String.raw`
            SELECT UNITS(SUM(position)) as units,
            ${
              convertCurrency("SUM(position)", [
                "USD",
                "HKD",
                "CNY",
              ])
            } AS market_value
            WHERE account_sortkey(account) ~ '^[01]' 
            AND NOT currency='CNY'
            GROUP BY currency
            ORDER BY market_value
          `,
        },
        {
          name: "Gold",
          bql: createClassifyBql("Assets:Gold", "CNY"),
        },
        {
          name: "Funds",
          bql: createClassifyBql("Assets:Funds", "CNY"),
        },
        {
          name: "Cash",
          bql: createClassifyBql(
            ["Assets:Bank", "Assets:AliPay", "Assets:WechatPay"],
            "CNY",
          ),
        },
        {
          name: "FinanceProduct",
          bql: createClassifyBql("Assets:FinanceProduct", "CNY"),
        },
        {
          name: "Limited",
          bql: createClassifyBql("Assets:Limited", "CNY"),
        },
      ]}
    >
      <b.Script fn={assetClasses} />
    </b.Panel>
  </b.DashBoard>
);

function createClassifyBql(
  accountPrefix: string | string[],
  currency: string,
): string {
  accountPrefix = Array.isArray(accountPrefix)
    ? accountPrefix
    : [accountPrefix];

  const regex = accountPrefix.map((prefix) => `(^${prefix})`).join("|");
  return String.raw`
    SELECT UNITS(SUM(position)) as units,
    ${convertCurrency("SUM(position)", ["USD", "HKD", "CNY"])} AS market_value
    WHERE currency='${currency}' AND account ~ '${regex}'
    GROUP BY currency, cost_currency
    ORDER BY market_value
  `;
}