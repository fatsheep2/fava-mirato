/** @jsx JSX.h */
import * as b from "../utils.ts";
import { JSX } from "../jsx/jsx-runtime.ts";
import { mainTitle } from "../common.ts";
import { convertCurrency } from "../utils.ts";

/**
 * 年度旅行支出图表脚本
 */
const yearlyTravelExpensesScript: b.ScriptFunction = (
  ledger,
  panel,
  helpers,
  window
) => {
  const currencyFormat = b.createCurrencyFormatter(ledger.ccy);
  const years = helpers.iterateYears(ledger.dateFirst, ledger.dateLast);
  const amounts: Record<string, number> = {};

  // 验证查询结果
  console.log("📅 年度旅行支出查询结果:", panel.queries[0].result);
  console.log("📅 查询结果行数:", panel.queries[0].result.length);
  
  if (!b.validateQueryResult(panel.queries[0].result, ["total_amount", "trip_info", "total_transactions"])) {
    console.warn("年度旅行支出查询结果格式错误");
    console.warn("期望字段: total_amount, trip_info, total_transactions");
    console.warn("实际字段:", Object.keys(panel.queries[0].result[0] || {}));
    return {};
  }

  // 计算2025年总旅行支出
  let total2025 = 0;
  const tripDetails: Record<string, { amount: number; transactions: number }> = {};
  
  for (let row of panel.queries[0].result) {
    const rowAmount = b.safeGet(row.total_amount, ledger.ccy, 0);
    const tripInfo = row.trip_info;
    const transactions = row.total_transactions || 0;
    
    // 提取目的地名称
    const match = tripInfo.match(/trip-([^-]+)-(\d{4})/);
    if (match) {
      const destination = match[1];
      const year = match[2];
      
      console.log("📅 目的地:", destination, "年份:", year, "金额:", rowAmount, "币种:", ledger.ccy, "交易数:", transactions);
      
      if (year === "2025") {
        tripDetails[destination] = { amount: rowAmount, transactions: transactions };
        total2025 += rowAmount;
      }
    }
  }
  
  amounts["2025"] = total2025;
  console.log("📅 2025年总旅行支出:", total2025);
  console.log("📅 各目的地支出:", tripDetails);
  console.log("📅 最终年度金额数据:", amounts);

  // 准备堆积图数据
  const destinationsList = Object.entries(tripDetails)
    .map(([destination, info]) => ({
      destination,
      amount: info.amount,
      transactions: info.transactions,
    }))
    .sort((a, b) => b.amount - a.amount); // 按金额从大到小排序

  // 获取所有目的地
  const destinationNames = destinationsList.map(item => item.destination);

  // 准备堆积图系列数据
  const series = destinationsList.map((dest, index) => ({
    name: dest.destination,
    type: 'bar',
    stack: 'total',
    data: [dest.amount], // 只显示一个数据点
    label: {
      show: true,
      position: 'inside',
      fontSize: 10,
      color: '#fff',
      backgroundColor: 'rgba(0,0,0,0.7)',
      borderRadius: 2,
      padding: [2, 4],
      formatter: (params: any) => {
        const value = params.value;
        return value > 0 ? currencyFormat.format(value) : '';
      }
    },
    itemStyle: {
      color: (params: any) => {
        const colors = ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de', '#3ba272', '#fc8452', '#9a60b4'];
        return colors[index % colors.length];
      },
    },
    emphasis: {
      focus: 'series'
    }
  }));

  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow'
      },
      formatter: (params: any) => {
        let tooltip = `2025年旅行总支出<br/>`;
        let total = 0;
        
        // 显示每个目的地的金额
        params.forEach((param: any) => {
          if (param.value > 0) {
            const dest = destinationsList.find(d => d.destination === param.name);
            tooltip += `${param.marker} ${param.name}: ${currencyFormat.format(param.value)} (${dest?.transactions || 0}笔)<br/>`;
            total += param.value;
          }
        });
        
        tooltip += `<br/>总支出: ${currencyFormat.format(total)}<br/>`;
        tooltip += `总交易次数: ${destinationsList.reduce((sum, dest) => sum + dest.transactions, 0)}次`;
        
        return tooltip;
      },
    },
    grid: {
      containLabel: true,
      left: '15%',
      right: '5%',
      top: '15%',
      bottom: '10%',
    },
    xAxis: {
      type: "category",
      data: ["2025"],
    },
    yAxis: {
      type: "value",
      axisLabel: {
        formatter: currencyFormat.format,
      },
    },
    series: series,
    legend: {
      data: destinationNames,
      top: 10,
      right: '5%',
      itemWidth: 15,
      itemHeight: 15,
      textStyle: {
        fontSize: 11,
      },
      pageButtonItemGap: 5,
      pageButtonGap: 5,
      pageButtonPosition: 'end',
      pageIconSize: 12,
    },
    onClick: (event: any) => {
      const link = panel.queries[0].link
        ?.replaceAll("#", "%23")
        ?.replace("{time}", event.name);
      if (link) {
        (window as any).open(helpers.urlFor(link));
      }
    },
  };
};

/**
 * 旅行目的地统计脚本
 */
const travelDestinationsScript: b.ScriptFunction = (
  ledger,
  panel,
  helpers,
  window
) => {
  const currencyFormat = b.createCurrencyFormatter(ledger.ccy);
  const destinations: Record<string, { total: number; categories: Record<string, number>; transactions: number }> = {};

  // 验证查询结果
  if (
    !b.validateQueryResult(panel.queries[0].result, ["amount", "account", "trip_info", "transactions"])
  ) {
    console.warn("旅行目的地查询结果格式错误");
    return {};
  }

  // 处理旅行目的地数据
  console.log("🔍 旅行目的地查询结果:", panel.queries[0].result);
  console.log("🔍 查询结果行数:", panel.queries[0].result.length);
  
  // 按目的地分组数据
  
  for (const row of panel.queries[0].result) {
    console.log("🔍 处理行数据:", row);
    console.log("🔍 行标签:", row.trip_info);
    console.log("🔍 行账户:", row.account);
    console.log("🔍 行金额:", row.amount);
    
    // 处理标签字符串，格式如: "frozenset({'trip-GuangDong-2025'})"
    let tripTag: string | null = null;
    if (typeof row.trip_info === 'string') {
      // 使用正则表达式提取 trip-目的地-年份
      const match = row.trip_info.match(/trip-([^-]+)-(\d{4})/);
      if (match) {
        tripTag = `trip-${match[1]}-${match[2]}`;
      }
    }
    
    console.log("🔍 找到的trip标签:", tripTag);

    if (tripTag) {
      // 解析 trip-目的地-年份 格式
      const parts = tripTag.split("-");
      console.log("🔍 标签分割结果:", parts);
      
      if (parts.length >= 3) {
        const destination = parts[1]; // 目的地名称
        const year = parts[2]; // 年份
        
        console.log("🔍 解析出目的地:", destination, "年份:", year);
        
        if (!(destination in destinations)) {
          destinations[destination] = { total: 0, categories: {}, transactions: 0 };
        }
        
        // 提取账户分类
        const accountParts = row.account.split(":");
        let category = accountParts[accountParts.length - 1] || "其他";
        
        // 中文分类名称映射
        const categoryMap: Record<string, string> = {
          Transport: "交通", Accommodation: "住宿", Food: "餐饮", Shopping: "购物",
          Entertainment: "娱乐", Sightseeing: "观光", Souvenir: "纪念品",
          Insurance: "保险", Visa: "签证", Other: "其他", Drink: "饮料",
          Meal: "餐饮", Snack: "零食", Shower: "洗浴", Electricity: "电费",
          Internet: "网络费", Rent: "房租", Exchange: "红包转账",
          Gifts: "人情支出", Bus: "公交地铁", Taxi: "出租车", Bike: "共享单车",
        };
        
        category = categoryMap[category] || category;
        
        const rowValue = b.safeGet(row.amount, ledger.ccy, 0);
        console.log("🔍 行金额:", rowValue, "币种:", ledger.ccy, "分类:", category);
        
        destinations[destination].total += rowValue;
        destinations[destination].categories[category] = (destinations[destination].categories[category] || 0) + rowValue;
        destinations[destination].transactions += row.transactions || 0;
        
        console.log("🔍 目的地累计金额:", destinations[destination].total);
      }
    }
  }
  
  console.log("🔍 最终目的地数据:", destinations);

  // 转换为堆积图数据格式
  const destinationsList = Object.entries(destinations)
    .map(([destination, info]) => ({
      destination,
      total: Math.abs(info.total),
      categories: info.categories,
      transactions: info.transactions,
    }))
    .sort((a, b) => b.total - a.total); // 按总金额从大到小排序

  // 获取所有分类并按总金额排序（占比最小的在最左边）
  const allCategories = new Set<string>();
  destinationsList.forEach(dest => {
    Object.keys(dest.categories).forEach(cat => allCategories.add(cat));
  });
  
  // 计算每个分类的总金额，然后按金额从小到大排序
  const categoryTotals = Array.from(allCategories).map(category => {
    const total = destinationsList.reduce((sum, dest) => sum + Math.abs(dest.categories[category] || 0), 0);
    return { category, total };
  });
  
  const categoryList = categoryTotals
    .sort((a, b) => a.total - b.total) // 按金额从小到大排序，占比最小的在最左边
    .map(item => item.category);

  // 准备堆积图数据
  const series = categoryList.map(category => ({
    name: category,
    type: 'bar',
    stack: 'total',
    data: destinationsList.map(dest => Math.abs(dest.categories[category] || 0)),
    label: {
      show: true,
      position: 'inside',
      fontSize: 10,
      color: '#fff',
      backgroundColor: 'rgba(0,0,0,0.7)',
      borderRadius: 2,
      padding: [2, 4],
      formatter: (params: any) => {
        const value = params.value;
        return value > 0 ? currencyFormat.format(value) : '';
      }
    },
    itemStyle: {
      color: (params: any) => {
        const colors = ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de', '#3ba272', '#fc8452', '#9a60b4'];
        return colors[params.seriesIndex % colors.length];
      },
    },
    emphasis: {
      focus: 'series'
    }
  }));

  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow'
      },
      formatter: (params: any) => {
        // 获取当前目的地
        const destination = params[0].name;
        const dest = destinationsList.find(d => d.destination === destination);
        
        if (!dest) return '';
        
        let tooltip = `${destination}<br/>`;
        let total = 0;
        
        // 显示每个分类的金额
        params.forEach((param: any) => {
          if (param.value > 0) {
            tooltip += `${param.marker} ${param.seriesName}: ${currencyFormat.format(param.value)}<br/>`;
            total += param.value;
          }
        });
        
        tooltip += `<br/>总支出: ${currencyFormat.format(total)}<br/>`;
        tooltip += `交易次数: ${dest.transactions}次`;
        
        return tooltip;
      },
    },
    grid: {
      containLabel: true,
      left: '15%',
      right: '5%',
      top: '15%',
      bottom: '10%',
    },
    xAxis: {
      type: "value",
      axisLabel: {
        formatter: currencyFormat.format,
      },
    },
    yAxis: {
      type: "category",
      data: destinationsList.map(item => item.destination),
      axisLabel: {
        margin: 16,
        fontSize: 12,
        color: '#333',
        backgroundColor: '#fff',
        padding: [4, 8],
        borderRadius: 3,
        border: '1px solid #e0e0e0',
      },
      axisTick: {
        show: false,
      },
      axisLine: {
        lineStyle: {
          color: '#e0e0e0',
        },
      },
    },
    series: series,
    legend: {
      data: categoryList,
      top: 10,
      right: '5%',
      itemWidth: 15,
      itemHeight: 15,
      textStyle: {
        fontSize: 11,
      },
      pageButtonItemGap: 5,
      pageButtonGap: 5,
      pageButtonPosition: 'end',
      pageIconSize: 12,
    },
    onClick: (event: any) => {
      const destination = event.name;
      const link = panel.queries[0].link
        ?.replaceAll("#", "%23")
        ?.replace("{destination}", destination);
      if (link) {
        (window as any).open(helpers.urlFor(link));
      }
    },
  };
};

/**
 * 旅行支出分类脚本
 */
const travelCategoriesScript: b.ScriptFunction = (
  ledger,
  panel,
  helpers,
  window
) => {
  const currencyFormat = b.createCurrencyFormatter(ledger.ccy);
  const categories: Record<string, number> = {};

  // 验证查询结果
  if (!b.validateQueryResult(panel.queries[0].result, ["value", "account", "transactions"])) {
    console.warn("旅行支出分类查询结果格式错误");
    return {};
  }

  // 处理旅行支出分类
  console.log("🍽️ 旅行支出分类查询结果:", panel.queries[0].result);
  console.log("🍽️ 查询结果行数:", panel.queries[0].result.length);
  
  for (const row of panel.queries[0].result) {
    console.log("🍽️ 处理行数据:", row);
    const account = row.account;
    const value = b.safeGet(row.value, ledger.ccy, 0);
    const transactions = row.transactions || 0;
    
    console.log("🍽️ 账户:", account, "金额:", value, "币种:", ledger.ccy, "交易数:", transactions);

    // 提取账户分类
    const accountParts = account.split(":");
    let category = accountParts[accountParts.length - 1] || "其他";
    
    console.log("🍽️ 账户分割:", accountParts, "分类:", category);

    // 中文分类名称映射
    const categoryMap: Record<string, string> = {
      Transport: "交通",
      Accommodation: "住宿",
      Food: "餐饮",
      Shopping: "购物",
      Entertainment: "娱乐",
      Sightseeing: "观光",
      Souvenir: "纪念品",
      Insurance: "保险",
      Visa: "签证",
      Other: "其他",
      Drink: "饮料",
      Meal: "餐饮",
      Snack: "零食",
      Shower: "洗浴",
      Electricity: "电费",
      Internet: "网络费",
      Rent: "房租",
      Exchange: "红包转账",
      Gifts: "人情支出",
      Bus: "公交地铁",
      Taxi: "出租车",
      Bike: "共享单车",
    };

    category = categoryMap[category] || category;
    console.log("🍽️ 最终分类:", category);

    if (!(category in categories)) {
      categories[category] = 0;
    }
    categories[category] += Math.abs(value);
    console.log("🍽️ 分类累计金额:", categories[category]);
  }
  
  console.log("🍽️ 最终分类数据:", categories);

  // 重新获取数据以包含交易数量信息
  const dataWithTransactions: Array<{name: string, value: number, transactions: number}> = [];
  
  for (const row of panel.queries[0].result) {
    const account = row.account;
    const value = b.safeGet(row.value, ledger.ccy, 0);
    const transactions = row.transactions || 0;
    
    const accountParts = account.split(":");
    let category = accountParts[accountParts.length - 1] || "其他";
    
    const categoryMap: Record<string, string> = {
      Transport: "交通", Accommodation: "住宿", Food: "餐饮", Shopping: "购物",
      Entertainment: "娱乐", Sightseeing: "观光", Souvenir: "纪念品",
      Insurance: "保险", Visa: "签证", Other: "其他", Drink: "饮料",
      Meal: "餐饮", Snack: "零食", Shower: "洗浴", Electricity: "电费",
      Internet: "网络费", Rent: "房租", Exchange: "红包转账",
      Gifts: "人情支出", Bus: "公交地铁", Taxi: "出租车", Bike: "共享单车",
    };
    
    category = categoryMap[category] || category;
    
    dataWithTransactions.push({
      name: category,
      value: Math.abs(value),
      transactions: transactions
    });
  }
  
  const data = dataWithTransactions
    .sort((a, b) => b.value - a.value);

  return {
    tooltip: {
      formatter: (params: any) => {
        const item = data[params.dataIndex];
        return `${params.marker} ${params.name}<br/>
                <span style="padding-left: 15px; font-weight: bold;">${currencyFormat.format(
                  params.value
                )}</span> (${params.percent.toFixed(0)}%)<br/>
                交易次数: ${item.transactions}次`;
      },
    },
    series: [
      {
        type: "pie",
        data,
        radius: ['40%', '70%'],
        avoidLabelOverlap: false,
        label: {
          show: true,
          formatter: '{b}: {d}%',
        },
        emphasis: {
          label: {
            show: true,
            fontSize: '14',
            fontWeight: 'bold',
          },
        },
      },
    ],
  };
};

/**
 * 旅行仪表盘
 */
export const traveling = (
  <b.DashBoard name="旅行">
    {/* 年度旅行支出 */}
    <b.Panel
      title="年度旅行支出 📅"
      type="echarts"
      link={`../../income_statement/?filter=#trip-`}
      queries={[
        {
          bql: String.raw`
            SELECT 
              str(tags) as trip_info,
              ${convertCurrency(
                "SUM(position)",
                ["USD", "HKD", "{{ledger.ccy}}"],
                "LAST(date)"
              )} AS total_amount,
              COUNT(*) as total_transactions
            WHERE str(tags) ~ 'trip-.*-20[0-9][0-9]' 
              AND account ~ '^Expenses:'
            GROUP BY str(tags)
            ORDER BY str(tags)
          `,
        },
      ]}
    >
      <b.Script fn={yearlyTravelExpensesScript} />
    </b.Panel>

    {/* 旅行目的地 */}
    <b.Panel
      title="旅行目的地 ✈️"
      type="echarts"
      link={`../../income_statement/?filter=#trip-`}
      queries={[
        {
          bql: String.raw`
            SELECT 
              account,
              str(tags) as trip_info,
              ${convertCurrency("SUM(position)", [
                "USD",
                "HKD",
                "{{ledger.ccy}}",
              ])} AS amount,
              COUNT(*) as transactions
            WHERE str(tags) ~ 'trip-.*-2025'
              AND account ~ '^Expenses:' 
            GROUP BY account, str(tags)
            ORDER BY str(tags), account
          `,
        },
      ]}
    >
      <b.Script fn={travelDestinationsScript} />
    </b.Panel>

    {/* 旅行支出分类 */}
    <b.Panel
      title="旅行支出分类 🍽️"
      type="echarts"
      link={`../../income_statement/?filter=#trip-`}
      queries={[
        {
          bql: String.raw`
            SELECT 
              account, 
              ${convertCurrency("SUM(position)", [
                "USD",
                "HKD",
                "{{ledger.ccy}}",
              ])} AS value,
              COUNT(*) as transactions
            WHERE str(tags) ~ 'trip-.*-2025' 
              AND account ~ '^Expenses:' 
            GROUP BY account
            ORDER BY value DESC
          `,
        },
      ]}
    >
      <b.Script fn={travelCategoriesScript} />
    </b.Panel>
  </b.DashBoard>
);
