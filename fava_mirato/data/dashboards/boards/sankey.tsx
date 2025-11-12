/** @jsx JSX.h */
import * as b from "../utils.ts";
import { JSX } from "../jsx/jsx-runtime.ts";
import { mainTitle } from "../common.ts";

/**
 * 桑基图脚本
 */
const sankeyScript: b.ScriptFunction = (ledger, panel, helpers, window) => {
  const currencyFormat = b.createCurrencyFormatter(ledger.ccy);
  const days = (new Date(ledger.dateLast).getTime() - new Date(ledger.dateFirst).getTime()) /
    (1000 * 60 * 60 * 24) + 1;
  const divisor = days / (365 / 12); // 月均化
  const valueThreshold = 10; // 跳过低于此值的节点

  const nodes: Array<{ name: string; label?: string }> = [
    { name: "收入" },
  ];
  const links: Array<{ source: string; target: string; value: number }> = [];
  
  /**
   * 递归添加节点
   */
  function addNode(root: any) {
    if (!root.children || root.children.length === 0) {
      return;
    }
    
    for (let node of root.children) {
      let label = node.name.split(":").pop();

      // 跳过只有单个子节点的传递账户
      while (node.children && node.children.length === 1) {
        node = node.children[0];
        label += ":" + node.name.split(":").pop();
      }

      // 跳过低于阈值的节点或NaN值
      const nodeValue = node.value / divisor;
      if (Math.abs(nodeValue) < valueThreshold || isNaN(nodeValue)) {
        continue;
      }

      nodes.push({ name: node.name, label });
      
      if (node.name.startsWith("Income:")) {
        links.push({
          source: node.name,
          target: "收入",
          value: -nodeValue,
        });
      } else {
        links.push({
          source: "收入",
          target: node.name,
          value: nodeValue,
        });
      }
      addNode(node);
    }
  }

  // 验证查询结果
  if (!b.validateQueryResult(panel.queries[0].result, ['value', 'account'])) {
    console.warn("桑基图查询结果格式错误");
    return {
      align: "left",
      valueFormatter: currencyFormat.format,
      data: { nodes: [], links: [] }
    };
  }

  const accountTree = helpers.buildAccountTree(
    panel.queries[0].result,
    (row: any) => b.safeGet(row.value, ledger.ccy, 0),
  );
  
  if (accountTree.children && accountTree.children.length >= 2) {
    // 确保 Income 和 Expenses 节点存在
    const incomeNode = accountTree.children.find((child: any) => child.name === "Income");
    const expensesNode = accountTree.children.find((child: any) => child.name === "Expenses");
    
    if (incomeNode) {
      addNode(incomeNode);
    }
    if (expensesNode) {
      addNode(expensesNode);
    }
    
    // 计算储蓄
    const incomeValue = incomeNode ? -incomeNode.value / divisor : 0;
    const expensesValue = expensesNode ? expensesNode.value / divisor : 0;
    const savings = incomeValue - expensesValue;
    
    if (savings > 0 && !isNaN(savings)) {
      nodes.push({ name: "储蓄" });
      links.push({
        source: "收入",
        target: "储蓄",
        value: savings,
      });
    }
  }

  return {
    align: "left",
    valueFormatter: currencyFormat.format,
    data: {
      nodes,
      links,
    },
    onClick: (event: any, node: any) => {
      if (node.name === "储蓄") return;
      const time = new URLSearchParams((window as any).location.search).get("time") ?? "";
      const link = panel.queries[0].link
        ?.replaceAll("#", "%23")
        ?.replace("{account}", node.name)
        ?.replace("{time}", time);
      if (link) {
        (window as any).open(helpers.urlFor(link));
      }
    },
  };
};

/**
 * 桑基图仪表盘
 */
export const sankey = (
  <b.DashBoard name="桑基图">
    <b.Panel
      title="收支流向图"
      type="d3_sankey"
      height="800px"
      link={`../../income_statement`}
      queries={[
        {
          bql: String.raw`
            SELECT account, CONVERT(SUM(position), '{{ledger.ccy}}') AS value
            WHERE account ~ '^(Income|Expenses):' AND NOT 'pretax' in tags
            GROUP BY account
            ORDER BY account
          `,
          link: `../../account/{account}/?time={time}`,
        },
      ]}
    >
      <b.Script fn={sankeyScript} />
    </b.Panel>
  </b.DashBoard>
);
