/** @jsx JSX.h */
import * as b from "../utils.ts";
import { JSX } from "../jsx/jsx-runtime.ts";
import { mainTitle } from "../common.ts";

const averageIncomeScript: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });
  const days =
    (Number(new Date(ledger.dateLast)) - Number(new Date(ledger.dateFirst))) /
      (1000 * 60 * 60 * 24) +
    1;
  const months = days / (365 / 12);
  const value = currencyFormatter.format(
    -panel.queries[0].result[0].value[ledger.ccy] / months
  );
  return `<div style="font-size: 40px; font-weight: bold; color: #3daf46; text-align: center;">${value}</div>`;
};

const averageExpenseScript: b.ScriptFunction = (ledger, panel) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });
  const days =
    (Number(new Date(ledger.dateLast)) - Number(new Date(ledger.dateFirst))) /
      (1000 * 60 * 60 * 24) +
    1;
  const months = days / (365 / 12);
  const value = currencyFormatter.format(
    panel.queries[0].result[0].value[ledger.ccy] / months
  );
  return `<div style="font-size: 40px; font-weight: bold; color: #af3d3d; text-align: center;">${value}</div>`;
};

const averageSavingsScript: b.ScriptFunction = (ledger, panel) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });
  const percentFormat = new Intl.NumberFormat(undefined, {
    style: "percent",
    maximumFractionDigits: 0,
  });
  const days =
    (Number(new Date(ledger.dateLast)) - Number(new Date(ledger.dateFirst))) /
      (1000 * 60 * 60 * 24) +
    1;
  const months = days / (365 / 12);
  const income = -panel.queries[0].result[0].value[ledger.ccy];
  const expenses = panel.queries[1].result[0].value[ledger.ccy];
  const rate = (income - expenses) / months;
  const ratePercent = income === 0 ? 0 : 1 - expenses / income;
  const value = `${currencyFormatter.format(rate)} (${percentFormat.format(
    ratePercent
  )})`;
  return `<div style="font-size: 40px; font-weight: bold; color: #3daf46; text-align: center;">${value}</div>`;
};

const savingsHeatmapScript: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });
  const monthFormatter = new Intl.DateTimeFormat(undefined, { month: "short" })
    .format;
  const years = helpers.iterateYears(ledger.dateFirst, ledger.dateLast);

  // the beancount query only returns months where there was at least one matching transaction, therefore we group by month
  const monthly: Record<string, number> = {};
  const yearly: Record<string, number> = {};
  for (let row of panel.queries[0].result) {
    const savings = -row.value[ledger.ccy];
    monthly[`${row.year}-${row.month}`] = savings;
    yearly[row.year] = (yearly[row.year] ?? 0) + savings;
  }

  const data: Array<[string, number]> = [];
  for (const year of years) {
    data.push([`${year}`, yearly[year] ?? 0]);
    for (let month = 1; month <= 12; month++) {
      data.push([`${year}-${month}`, monthly[`${year}-${month}`] ?? 0]);
    }
  }
  const max = Math.max(
    ...data.map(([label, val]) => (label.includes("-") ? Math.abs(val) : 0))
  );
  const maxRounded = Math.round(max * 100) / 100;

  return {
    tooltip: {
      position: "top",
      valueFormatter: currencyFormatter.format,
    },
    grid: {
      top: 30,
      height: Math.min(50 * years.length, 280),
      bottom: 100,
    },
    xAxis: {
      type: "category",
    },
    yAxis: {
      type: "category",
    },
    visualMap: {
      min: -maxRounded,
      max: maxRounded,
      calculable: true,
      orient: "horizontal",
      left: "center",
      bottom: 0,
      itemHeight: 400,
      inRange: {
        color: ["#af3d3d", "#fff", "#3daf46"],
      },
      formatter: currencyFormatter.format,
    },
    series: [
      {
        type: "heatmap",
        data: data.map(([label, value]) => {
          if (!label.includes("-")) {
            return ["Entire Year", label, value];
          }
          const [year, month] = label.split("-");
          const monthLocale = monthFormatter(new Date(parseInt(year), parseInt(month) - 1, 1));
          return [monthLocale, year, value];
        }),
        label: {
          show: true,
          formatter: (params: any) => currencyFormatter.format(params.data[2]),
        },
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowColor: "rgba(0, 0, 0, 0.5)",
          },
        },
      },
    ],
    onClick: (event: any) => {
      let time = data[event.dataIndex][0];
      if (time.includes("-")) {
        const [year, month] = time.split("-");
        time = `${year}-${month.padStart(2, "0")}`;
      }
      const link = panel.queries[0].link?.replace("{time}", time);
      if (link) {
        (window as any).open(helpers.urlFor(link));
      }
    },
  };
};

const incomeCategoriesScript: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });
  const days = (Number(new Date(ledger.dateLast)) - Number(new Date(ledger.dateFirst))) / (1000 * 60 * 60 * 24) + 1;
  const divisor = days / (365 / 12);

  // 简单的账户名称处理
  const getAccountDisplayName = (account: string) => {
    const parts = account.split(":");
    const lastPart = parts[parts.length - 1];
    // 简单的英文到中文映射
    const nameMap: Record<string, string> = {
      Salary: "工资",
      Bonus: "奖金",
      Investment: "投资",
      Food: "餐饮",
      Transport: "交通",
      Shopping: "购物",
      Entertainment: "娱乐",
      Travel: "旅行",
      Medical: "医疗",
      Education: "教育",
      Housing: "住房",
      Utilities: "水电费",
      Insurance: "保险",
      Tax: "税费",
    };
    return nameMap[lastPart] || lastPart;
  };

  const accountTree = helpers.buildAccountTree(
    panel.queries[0].result,
    (row: any) => -(row.value[ledger.ccy] ?? 0) / divisor,
    (parts: string[], i: number) => {
      const account = parts.slice(0, i + 1).join(":");
      return getAccountDisplayName(account);
    }
  );

  // use click event on desktop, dblclick on mobile
  const clickEvt = (window as any).screen.width < 800 ? "onDblClick" : "onClick";

  return {
    tooltip: {
      valueFormatter: currencyFormatter.format,
    },
    color: [
      "#5470c6",
      "#91cc75",
      "#fac858",
      "#ee6666",
      "#73c0de",
      "#3ba272",
      "#fc8452",
      "#9a60b4",
      "#ea7ccc",
      "#ff9f7f",
    ],
    series: [
      {
        type: "sunburst",
        radius: "100%",
        label: {
          minAngle: 20,
        },
        nodeClick: false,
        data: accountTree.children[0]?.children ?? [],
      },
    ],
    [clickEvt]: (event: any) => {
      const account = "Income" + event.treePathInfo.map((i: any) => i.name).join(":");
      const link = panel.queries[0].link?.replace("{account}", account);
      if (link) {
        (window as any).open(helpers.urlFor(link));
      }
    },
  };
};

const expenseCategoriesScript: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });
  const days = (Number(new Date(ledger.dateLast)) - Number(new Date(ledger.dateFirst))) / (1000 * 60 * 60 * 24) + 1;
  const divisor = days / (365 / 12);

  // 简单的账户名称处理
  const getAccountDisplayName = (account: string) => {
    const parts = account.split(":");
    const lastPart = parts[parts.length - 1];
    // 简单的英文到中文映射
    const nameMap: Record<string, string> = {
      Salary: "工资",
      Bonus: "奖金",
      Investment: "投资",
      Food: "餐饮",
      Transport: "交通",
      Shopping: "购物",
      Entertainment: "娱乐",
      Travel: "旅行",
      Medical: "医疗",
      Education: "教育",
      Housing: "住房",
      Utilities: "水电费",
      Insurance: "保险",
      Tax: "税费",
    };
    return nameMap[lastPart] || lastPart;
  };

  const accountTree = helpers.buildAccountTree(
    panel.queries[0].result,
    (row: any) => (row.value[ledger.ccy] ?? 0) / divisor,
    (parts: string[], i: number) => {
      const account = parts.slice(0, i + 1).join(":");
      return getAccountDisplayName(account);
    }
  );

  // use click event on desktop, dblclick on mobile
  const clickEvt = (window as any).screen.width < 800 ? "onDblClick" : "onClick";

  return {
    tooltip: {
      valueFormatter: currencyFormatter.format,
    },
    color: [
      "#ff6b6b",
      "#4ecdc4",
      "#45b7d1",
      "#96ceb4",
      "#feca57",
      "#ff9ff3",
      "#54a0ff",
      "#5f27cd",
      "#00d2d3",
      "#ff9f43",
    ],
    series: [
      {
        type: "sunburst",
        radius: "100%",
        label: {
          minAngle: 20,
        },
        nodeClick: false,
        data: accountTree.children[0]?.children ?? [],
      },
    ],
    [clickEvt]: (event: any) => {
      const account = "Expenses" + event.treePathInfo.map((i: any) => i.name).join(":");
      const link = panel.queries[0].link?.replace("{account}", account);
      if (link) {
        (window as any).open(helpers.urlFor(link));
      }
    },
  };
};

const expenseLine: b.ScriptFunction = (ledger, panel, helpers, window) => {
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
        data: months.map((month: string) => amounts[month] ?? 0),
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

const yearOverYearScript: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });
  const years = helpers.iterateYears(ledger.dateFirst, ledger.dateLast);
  const maxAccounts = 7; // number of accounts to show, sorted by sum

  // 简单的账户名称处理
  const getAccountDisplayName = (account: string) => {
    const parts = account.split(":");
    const lastPart = parts[parts.length - 1];
    // 简单的英文到中文映射
    const nameMap: Record<string, string> = {
      Salary: "工资",
      Bonus: "奖金",
      Investment: "投资",
      Food: "餐饮",
      Transport: "交通",
      Shopping: "购物",
      Entertainment: "娱乐",
      Travel: "旅行",
      Medical: "医疗",
      Education: "教育",
      Housing: "住房",
      Utilities: "水电费",
      Insurance: "保险",
      Tax: "税费",
    };
    return nameMap[lastPart] || lastPart;
  };

  const accountSums: Record<string, number> = {};
  const amounts: Record<string, any> = {};

  for (let row of panel.queries[0].result) {
    if (!(row.account in accountSums)) accountSums[row.account] = 0;
    const value = row.account.startsWith("Income:") ? -row.value[ledger.ccy] : row.value[ledger.ccy];
    amounts[`${row.year}/${row.account}`] = value;
    accountSums[row.account] += value;
  }

  const accounts = Object.entries(accountSums)
    .sort(([, a], [, b]) => b - a)
    .map(([name]) => name)
    .slice(0, maxAccounts)
    .reverse();

  return {
    legend: {
      top: "bottom",
    },
    tooltip: {
      formatter: "{a}",
    },
    xAxis: {
      axisLabel: {
        formatter: currencyFormatter.format,
      },
    },
    yAxis: {
      data: accounts.map((account) => getAccountDisplayName(account)),
    },
    grid: {
      containLabel: true,
      left: 0,
    },
    series: years.map((year: number) => ({
      type: "bar",
      name: year,
      data: accounts.map((account) => amounts[`${year}/${account}`] ?? 0),
      label: {
        show: true,
        position: "right",
        formatter: (params: any) => currencyFormatter.format(params.value),
      },
    })),
    onClick: (event: any) => {
      const link = panel.queries[0].link
        ?.replaceAll("#", "%23")
        ?.replace("{account}", accounts[event.dataIndex])
        ?.replace("{time}", event.seriesName);
      if (link) {
        (window as any).open(helpers.urlFor(link));
      }
    },
  };
};

const expenseRankingScript: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: ledger.ccy,
    maximumFractionDigits: 0,
  });

  // 获取前10大支出
  const topExpenses = panel.queries[0].result
    .filter((row: any) => row.position && row.position.number > 0)
    .sort((a: any, b: any) => b.position.number - a.position.number)
    .slice(0, 10);

  const data = topExpenses.map((row: any, index: number) => ({
    name: row.narration || row.payee || `支出 ${index + 1}`,
    value: row.position.number,
    date: row.date,
  }));

  return {
    tooltip: {
      formatter: (params: any) => {
        const item = data[params.dataIndex];
        return `${item.name}<br/>金额: ${currencyFormatter.format(item.value)}<br/>日期: ${item.date}`;
      },
    },
    xAxis: {
      type: "category",
      data: data.map((item: any) => item.name),
      axisLabel: {
        rotate: 45,
        interval: 0,
      },
    },
    yAxis: {
      type: "value",
      axisLabel: {
        formatter: currencyFormatter.format,
      },
    },
    series: [
      {
        type: "bar",
        data: data.map((item: any) => item.value),
        itemStyle: {
          color: "#ff6b6b",
        },
        label: {
          show: true,
          position: "top",
          formatter: (params: any) => currencyFormatter.format(params.value),
        },
      },
    ],
  };
};

export const income_and_expenses = (
  <b.DashBoard name="收支">
    <b.Panel
      title="月均收入 💰"
      type="html"
      width="33.3%"
      link={`../../account/Income/?r=changes`}
      height="80px"
      queries={[
        {
          bql: "SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value WHERE account ~ '^Income:'",
        },
      ]}
    >
      <b.Script fn={averageIncomeScript} />
    </b.Panel>

    <b.Panel
      title="月均支出 💸"
      type="html"
      width="33.3%"
      link={`../../account/Expenses/?r=changes`}
      height="80px"
      queries={[
        {
          bql: "SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value WHERE account ~ '^Expenses:'",
        },
      ]}
    >
      <b.Script fn={averageExpenseScript} />
    </b.Panel>

    <b.Panel
      title="月均结余 ✨"
      type="html"
      width="33.3%"
      link={`../../income_statement/`}
      height="80px"
      queries={[
        {
          bql: "SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value WHERE account ~ '^Income:'",
        },
        {
          bql: "SELECT CONVERT(SUM(position), '{{ledger.ccy}}') AS value WHERE account ~ '^Expenses:'",
        },
      ]}
    >
      <b.Script fn={averageSavingsScript} />
    </b.Panel>

    <b.Panel
      title="储蓄热力图 💰"
      link={`../../income_statement/`}
      queries={[
        {
          bql: String.raw`
            SELECT year, month, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value
            WHERE account ~ '^(Income|Expenses):'
            GROUP BY year, month
          `,
          link: `../../income_statement/?time={time}`,
        },
      ]}
      type="echarts"
    >
      <b.Script fn={savingsHeatmapScript} />
    </b.Panel>

    <b.Panel
      title="收入分类 (每月) 💰"
      width="50%"
      link={`../../account/Income/?r=changes`}
      queries={[
        {
          bql: String.raw`
            SELECT root(account, 3) AS account, CONVERT(SUM(position), '{{ledger.ccy}}') AS value
            WHERE account ~ '^Income:'
            GROUP BY account
          `,
          link: `../../account/{account}/?r=changes`,
        },
      ]}
      type="echarts"
    >
      <b.Script fn={incomeCategoriesScript} />
    </b.Panel>

    <b.Panel
      title="支出分类（每月）💸"
      width="50%"
      link={`../../account/Expenses/?r=changes`}
      queries={[
        {
          bql: String.raw`
            SELECT root(account, 4) AS account, CONVERT(SUM(position), '{{ledger.ccy}}') AS value
            WHERE account ~ '^Expenses:'
            GROUP BY account
          `,
          link: `../../account/{account}/?r=changes`,
        },
      ]}
      type="echarts"
    >
      <b.Script fn={expenseCategoriesScript} />
    </b.Panel>

    <b.Panel
      title="餐饮支出 🥐"
      width="50%"
      link={`../../account/Expenses:Food/`}
      queries={[
        {
          bql: String.raw`
            SELECT year, month, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value
            WHERE account ~ '^Expenses:Food:'
            GROUP BY year, month
          `,
          link: `../../account/Expenses:Food/?time={time}`,
        },
      ]}
      type="echarts"
    >
      <b.Script fn={expenseLine} />
    </b.Panel>

    <b.Panel
      title="收入年度对比 💰"
      width="50%"
      height="700px"
      queries={[
        {
          bql: String.raw`
            SELECT year, root(account, 3) AS account, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value
            WHERE account ~ "^Income:"
            GROUP BY account, year
          `,
          link: `../../account/{account}/?time={time}`,
        },
      ]}
      type="echarts"
    >
      <b.Script fn={yearOverYearScript} />
    </b.Panel>

    <b.Panel
      title="支出年度对比 💸"
      width="50%"
      height="700px"
      queries={[
        {
          bql: String.raw`
            SELECT year, root(account, 3) AS account, CONVERT(SUM(position), '{{ledger.ccy}}', LAST(date)) AS value
            WHERE account ~ "^Expenses:"
            GROUP BY account, year
          `,
          link: `../../account/{account}/?time={time}`,
        },
      ]}
      type="echarts"
    >
      <b.Script fn={yearOverYearScript} />
    </b.Panel>

    <b.Panel
      title="支出排行榜 Top 10"
      queries={[
        {
          bql: String.raw`
            SELECT date, payee, narration, CONVERT(position, '{{ledger.ccy}}') as converted_position, position 
            WHERE account ~ "^Expenses:" 
            ORDER BY converted_position DESC 
            LIMIT 10
          `,
        },
      ]}
      type="jinja2"
      template={String.raw`
        {% import "_query_table.html" as querytable %}
        {{ querytable.querytable(favaledger, None, panel.queries[0].result_types, panel.queries[0].result) }}
      `}
    />
  </b.DashBoard>
);
