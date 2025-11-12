/** @jsx JSX.h */
import * as b from "../utils.ts";
import { JSX } from "../jsx/jsx-runtime.ts";
import { mainTitle } from "../common.ts";

const assetReminderScript: b.ScriptFunction = (ledger, panel, helpers, window) => {
  if (!b.validateQueryResult(panel.queries[0].result, [
    "account",
    "units",
    "balance_cny",
    "book_value",
    "market_value",
    "unrealized_profit_pct",
    "last_txn_date",
  ])) {
    return `<div style="padding: 20px; color: #666;">数据加载中...</div>`;
  }

  const results = panel.queries[0].result;
  const now = new Date();




  // 按账户层级分组显示 - 静态展开版本
  const groupedAccounts: any = {};
  
  results.forEach((row: any) => {
    const parts = row.account.split(':');
    const level1 = parts[0] || 'Unknown';
    const level2 = parts[1] || 'Unknown';
    
    if (!groupedAccounts[level1]) {
      groupedAccounts[level1] = {};
    }
    if (!groupedAccounts[level1][level2]) {
      groupedAccounts[level1][level2] = [];
    }
    groupedAccounts[level1][level2].push(row);
  });

  // 生成静态展开的HTML
  let html = `
    <div style="padding: 20px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
      <h2 style="margin: 0 0 20px 0; color: #333; font-size: 24px;">资产账户层级视图</h2>
      
      <div style="margin-bottom: 20px; padding: 15px; background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%); border-radius: 8px; border-left: 4px solid #667eea;">
        <div style="display: flex; align-items: center; gap: 20px; font-size: 14px; flex-wrap: wrap;">
          <div style="display: flex; align-items: center; gap: 8px;">
            <div style="width: 12px; height: 12px; border-radius: 50%; background-color: #28a745;"></div>
            <span>最近更新 (7天内)</span>
          </div>
          <div style="display: flex; align-items: center; gap: 8px;">
            <div style="width: 12px; height: 12px; border-radius: 50%; background-color: #ffc107;"></div>
            <span>需关注 (7-30天)</span>
          </div>
          <div style="display: flex; align-items: center; gap: 8px;">
            <div style="width: 12px; height: 12px; border-radius: 50%; background-color: #dc3545;"></div>
            <span>需更新 (30天以上)</span>
          </div>
        </div>
      </div>
      
      <div style="background: white; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); overflow: hidden;">
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 16px; font-weight: 600; font-size: 16px;">
          <div style="display: flex; align-items: center; justify-content: space-between;">
            <span>账户层级结构</span>
            <div style="display: flex; gap: 16px; font-size: 14px;">
              <span>总余额</span>
              <span>最后更新</span>
            </div>
          </div>
        </div>
        
        <div style="max-height: 500px; overflow-y: auto;">
  `;

  // 渲染分组后的账户 - 静态展开
  Object.keys(groupedAccounts).forEach((level1: string) => {
    const level1Accounts = groupedAccounts[level1];
    let level1Total = 0;
    let level1LatestUpdate = new Date(0);
    let level1Count = 0;
    
    // 计算一级分类统计
    Object.values(level1Accounts).forEach((level2Accounts: any) => {
      level2Accounts.forEach((account: any) => {
        level1Total += account.balance_cny?.CNY || 0;
        const updateDate = new Date(account.last_txn_date);
        if (updateDate > level1LatestUpdate) {
          level1LatestUpdate = updateDate;
        }
        level1Count++;
      });
    });
    
    const daysSinceUpdate = Math.floor((now.getTime() - level1LatestUpdate.getTime()) / (1000 * 60 * 60 * 24));
    let dateColor = "#28a745";
    let dateBgColor = "#d4edda";
    let dateText = "最近";
    if (daysSinceUpdate > 30) {
      dateColor = "#dc3545";
      dateBgColor = "#f8d7da";
      dateText = "需更新";
    } else if (daysSinceUpdate > 7) {
      dateColor = "#ffc107";
      dateBgColor = "#fff3cd";
      dateText = "需关注";
    }
    
    html += `
      <div style="margin-bottom: 8px;">
        <div style="
          display: flex;
          align-items: center;
          padding: 12px 16px;
          background: #f8f9fa;
          border-bottom: 1px solid #e0e0e0;
          font-weight: 600;
          color: #2c3e50;
        ">
          <span style="margin-right: 8px; font-size: 12px; color: #666;">📁</span>
          <div style="flex: 1;">
            ${level1} (${level1Count}个账户)
          </div>
          <div style="display: flex; align-items: center; gap: 16px;">
            <div style="font-weight: 600; color: #28a745;">
              ¥${level1Total.toLocaleString()}
            </div>
            <div>
              <span style="
                padding: 6px 12px;
                border-radius: 16px;
                font-size: 12px;
                font-weight: 600;
                background-color: ${dateBgColor};
                color: ${dateColor};
                border: 1px solid ${dateColor}20;
              ">
                ${dateText}
              </span>
              <div style="font-size: 10px; color: #999; margin-top: 2px;">
                ${daysSinceUpdate}天前
              </div>
            </div>
          </div>
        </div>
    `;
    
    // 渲染二级分类
    Object.keys(level1Accounts).forEach((level2: string) => {
      const accounts = level1Accounts[level2];
      let level2Total = 0;
      let level2LatestUpdate = new Date(0);
      
      accounts.forEach((account: any) => {
        level2Total += account.balance_cny?.CNY || 0;
        const updateDate = new Date(account.last_txn_date);
        if (updateDate > level2LatestUpdate) {
          level2LatestUpdate = updateDate;
        }
      });
      
      const level2DaysSinceUpdate = Math.floor((now.getTime() - level2LatestUpdate.getTime()) / (1000 * 60 * 60 * 24));
      let level2DateColor = "#28a745";
      let level2DateBgColor = "#d4edda";
      let level2DateText = "最近";
      if (level2DaysSinceUpdate > 30) {
        level2DateColor = "#dc3545";
        level2DateBgColor = "#f8d7da";
        level2DateText = "需更新";
      } else if (level2DaysSinceUpdate > 7) {
        level2DateColor = "#ffc107";
        level2DateBgColor = "#fff3cd";
        level2DateText = "需关注";
      }
      
      html += `
        <div style="margin-left: 20px; margin-bottom: 4px;">
          <div style="
            display: flex;
            align-items: center;
            padding: 10px 16px;
            background: #ffffff;
            border-bottom: 1px solid #e0e0e0;
            font-weight: 500;
            color: #333;
          ">
            <span style="margin-right: 8px; font-size: 12px; color: #666;">📂</span>
            <div style="flex: 1;">
              ${level2} (${accounts.length}个账户)
            </div>
            <div style="display: flex; align-items: center; gap: 16px;">
              <div style="font-weight: 600; color: #28a745;">
                ¥${level2Total.toLocaleString()}
              </div>
              <div>
                <span style="
                  padding: 4px 8px;
                  border-radius: 12px;
                  font-size: 11px;
                  font-weight: 600;
                  background-color: ${level2DateBgColor};
                  color: ${level2DateColor};
                  border: 1px solid ${level2DateColor}20;
                ">
                  ${level2DateText}
                </span>
                <div style="font-size: 9px; color: #999; margin-top: 2px;">
                  ${level2DaysSinceUpdate}天前
                </div>
              </div>
            </div>
          </div>
      `;
      
      // 渲染具体账户
      accounts.forEach((account: any) => {
        const accountDaysSinceUpdate = Math.floor((now.getTime() - new Date(account.last_txn_date).getTime()) / (1000 * 60 * 60 * 24));
        let accountDateColor = "#28a745";
        let accountDateBgColor = "#d4edda";
        let accountDateText = "最近";
        if (accountDaysSinceUpdate > 30) {
          accountDateColor = "#dc3545";
          accountDateBgColor = "#f8d7da";
          accountDateText = "需更新";
        } else if (accountDaysSinceUpdate > 7) {
          accountDateColor = "#ffc107";
          accountDateBgColor = "#fff3cd";
          accountDateText = "需关注";
        }
        
        html += `
          <div style="margin-left: 40px; padding: 8px 16px; background: #f8f9fa; border-bottom: 1px solid #e0e0e0;">
            <div style="display: flex; align-items: center; justify-content: space-between;">
              <div>
                <div style="font-weight: 500; color: #333; font-size: 14px;">
                  ${account.account.split(':').slice(-1)[0]}
                </div>
                <div style="font-size: 11px; color: #666;">
                  ${account.account}
                </div>
              </div>
              <div style="text-align: right;">
                <div style="font-weight: 600; color: #28a745; font-size: 14px;">
                  ¥${(account.balance_cny?.CNY || 0).toLocaleString()}
                </div>
                <span style="
                  padding: 3px 6px;
                  border-radius: 10px;
                  font-size: 10px;
                  font-weight: 600;
                  background-color: ${accountDateBgColor};
                  color: ${accountDateColor};
                ">
                  ${accountDateText}
                </span>
                <div style="font-size: 9px; color: #999; margin-top: 2px;">
                  ${accountDaysSinceUpdate}天前
                </div>
              </div>
            </div>
          </div>
        `;
      });
      
      html += `
        </div>
      `;
    });
    
    html += `
      </div>
    `;
  });

  html += `
        </div>
      </div>
    </div>
  `;

  return html;
};

export const assetReminderBoard = (
  <b.DashBoard name="资产提醒">
    <b.Panel
      type="html"
      title="资产提醒 💰"
      width="100%"
      height="600px"
      queries={[
        {
          bql: String.raw`
            SELECT
              account,
              units(sum(position)) as units,                           
              convert(sum(position), 'CNY') as balance_cny,            
              cost(sum(position)) as book_value,
              value(sum(position)) as market_value,
              safediv(
                (abs(sum(number(value(position)))) - abs(sum(number(cost(position))))),
                sum(number(cost(position)))
              ) * 100 as unrealized_profit_pct,
              max(date) as last_txn_date                               
            WHERE account_sortkey(account) ~ "^[01]"
            GROUP BY account, account_sortkey(account)
            ORDER BY account_sortkey(account)
          `,
        },
      ]}
    >
      <b.Script fn={assetReminderScript} />
    </b.Panel>
  </b.DashBoard>
);