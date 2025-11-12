#!/usr/bin/env -S deno run --allow-all --watch

import { stringify } from "https://deno.land/std@0.207.0/yaml/mod.ts";
import * as b from "./utils.ts";
import { overViewBoard } from "./boards/overview.tsx";
import { assetReminderBoard } from "./boards/asset-reminder.tsx";
import { assetBoard } from "./boards/assets.tsx";
import { traveling } from "./boards/traveling.tsx";
import { sankey } from "./boards/sankey.tsx";
import { projection } from "./boards/projection.tsx";
import { income_and_expenses } from "./boards/income_and_expenses.tsx";
import { financialHealthBoard } from "./boards/financial-health.tsx";

console.log("🚀 启动仪表盘构建器 (热更新模式)");
console.log("📁 监控目录: scripts/dashboards/");
console.log("📄 输出文件: dashboards.yaml");

/**
 * 构建仪表盘配置
 */
function buildDashboards() {
  try {
    console.log("🔨 开始构建仪表盘...");
    
    const config = b.DashBoards({
      children: [
        overViewBoard,
        financialHealthBoard,
        assetBoard,
        income_and_expenses,
        traveling,
        sankey,
        projection,
        assetReminderBoard
      ]
    });
    
    const yamlContent = stringify(config);
    Deno.writeTextFile("./dashboards.yaml", yamlContent);
    
    console.log("✅ 仪表盘构建完成!");
    console.log("📊 包含的仪表盘:");
    console.log("  - 总览 (overview)");
    console.log("  - 财务健康度 (financial-health)");
    console.log("  - 资产 (assets)");
    console.log("  - 收支 (income_and_expenses)");
    console.log("  - 旅行 (traveling)");
    console.log("  - 桑基图 (sankey)");
    console.log("  - 预测 (projection)");
    console.log("  - 资产提醒 (asset-reminder)");
    console.log("⏰", new Date().toLocaleString());
    console.log("─".repeat(50));
    
  } catch (error: any) {
    console.error("❌ 构建失败:", error.message);
    console.error("📍 错误位置:", error.stack);
    console.log("─".repeat(50));
  }
}

// 初始构建
buildDashboards();

// 监听文件变化
console.log("👀 正在监听文件变化...");
console.log("💡 修改任何 .tsx 文件将自动重新构建");
console.log("🛑 按 Ctrl+C 停止监听");