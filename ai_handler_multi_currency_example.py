"""
AI助手Handler改进示例 - 支持多币种处理

这个示例展示如何在AI助手中正确处理多币种查询:
1. 在AI提示词中强调多币种处理
2. 自动检测查询结果是否包含多币种
3. 自动转换为目标货币并展示
"""

from typing import Dict, Any
from fava_mirato.core.api import TemplateHandler, TemplateContext


class ImprovedAIAssistantHandler(TemplateHandler):
    """改进的AI助手Handler - 支持多币种"""

    def get_enhanced_system_prompt(self, context: TemplateContext) -> str:
        """生成增强的系统提示词 - 包含多币种处理指导"""

        # 获取账户列表
        accounts = context.get_accounts()
        account_names = [acc['name'] for acc in accounts[:10]]
        sample_accounts = ', '.join(account_names) if account_names else 'Assets:Cash'

        # 获取货币列表
        commodities = context.get_commodities()
        currencies = ', '.join(commodities[:10]) if commodities else 'USD, CNY'

        prompt = f"""你是Beancount BQL查询专家。

【重要】多币种处理规则:

1. 当用户查询"总支出"、"总收入"、"汇总"等需要求和的需求时:
   ✅ 必须按币种分组: GROUP BY currency
   ✅ 必须包含currency列: SELECT currency, sum(number) AS total
   ❌ 不要使用 sum(position) (会返回混合币种字典)

2. 多币种查询模板:
   ```
   SELECT currency, sum(number) AS total
   FROM postings
   WHERE account ~ '^Expenses'
   GROUP BY currency
   ORDER BY total DESC
   ```

3. 如果用户明确指定要看某个币种,可以添加过滤:
   WHERE currency = 'CNY'

4. 时间过滤使用 date_add 函数:
   date >= date_add(today(), -90)  -- 最近90天

可用账户: {sample_accounts}
可用货币: {currencies}

只返回BQL语句,不要解释。
"""
        return prompt

    async def handle_request(
        self, user_input: Dict[str, Any], context: TemplateContext
    ) -> Dict[str, Any]:
        """处理AI查询请求 - 增强版"""

        user_query = user_input.get('query', '')
        if not user_query:
            return {
                "success": False,
                "error": "缺少查询内容"
            }

        # 1. 使用增强的提示词调用AI生成BQL
        system_prompt = self.get_enhanced_system_prompt(context)
        # ... 调用 Ollama 或其他AI模型生成BQL ...
        # generated_bql = call_ai_model(system_prompt, user_query)

        # 假设已经生成了BQL(示例)
        generated_bql = """
        SELECT currency, sum(number) AS total
        FROM postings
        WHERE account ~ '^Expenses:Meal'
        GROUP BY currency
        """

        # 2. 执行BQL查询
        query_result = context.execute_bql(generated_bql)

        if not query_result.get('success'):
            return {
                "success": False,
                "error": query_result.get('error'),
                "generated_bql": generated_bql
            }

        # 3. 检测是否需要货币转换
        columns = query_result.get('columns', [])
        needs_conversion = 'currency' in columns

        converted_result = None
        summary = None

        if needs_conversion:
            # 自动转换为目标货币
            target_currency = 'CNY'  # 可以从配置读取

            converted_result = context.convert_query_result(
                query_result=query_result,
                target_currency=target_currency,
                amount_column='total',
                currency_column='currency'
            )

            # 计算汇总
            total_converted = 0.0
            breakdown = []

            for row in converted_result.get('rows', []):
                if len(row) >= 4:
                    currency = row[0]
                    original_amount = float(row[1]) if row[1] else 0
                    converted_amount = float(row[2]) if row[2] else 0

                    total_converted += converted_amount
                    breakdown.append({
                        'currency': currency,
                        'original_amount': original_amount,
                        'converted_amount': converted_amount
                    })

            summary = {
                'total': total_converted,
                'target_currency': target_currency,
                'breakdown': breakdown
            }

        # 4. 返回结果
        return {
            "success": True,
            "generated_bql": generated_bql,
            "query_result": query_result,
            "converted_result": converted_result,
            "summary": summary,
            "has_multi_currency": needs_conversion
        }


# ============================================
# 使用示例
# ============================================

def example_usage():
    """演示如何使用改进的Handler"""

    # 假设已经有了context
    # context = TemplateContext(ledger)

    handler = ImprovedAIAssistantHandler()

    # 用户查询
    user_input = {
        'query': '显示我最近3个月的午餐支出'
    }

    # 处理请求
    # result = await handler.handle_request(user_input, context)

    # 前端展示逻辑
    """
    if result['success']:
        print(f"生成的BQL: {result['generated_bql']}")

        if result['has_multi_currency']:
            # 展示多币种汇总
            summary = result['summary']
            print(f"总支出: {summary['total']:.2f} {summary['target_currency']}")
            print("明细:")
            for item in summary['breakdown']:
                print(f"  {item['currency']}: {item['original_amount']:.2f} "
                      f"→ {item['converted_amount']:.2f} {summary['target_currency']}")
        else:
            # 单币种结果
            print("查询结果:")
            for row in result['query_result']['rows']:
                print(row)
    """


# ============================================
# 前端展示组件示例(伪代码)
# ============================================

def render_multi_currency_result(result: Dict[str, Any]) -> str:
    """渲染多币种查询结果的HTML"""

    if not result.get('has_multi_currency'):
        # 普通表格展示
        return render_normal_table(result['query_result'])

    summary = result['summary']
    html = f"""
    <div class="multi-currency-result">
        <div class="summary-card">
            <h3>总计</h3>
            <div class="total-amount">
                {summary['total']:.2f} {summary['target_currency']}
            </div>
        </div>

        <div class="breakdown-section">
            <h4>币种明细</h4>
            <table>
                <thead>
                    <tr>
                        <th>货币</th>
                        <th>原始金额</th>
                        <th>转换为{summary['target_currency']}</th>
                    </tr>
                </thead>
                <tbody>
    """

    for item in summary['breakdown']:
        html += f"""
                    <tr>
                        <td>{item['currency']}</td>
                        <td>{item['original_amount']:.2f}</td>
                        <td>{item['converted_amount']:.2f}</td>
                    </tr>
        """

    html += """
                </tbody>
            </table>
        </div>

        <div class="note">
            <small>💡 金额已自动转换为 {target_currency}</small>
        </div>
    </div>
    """

    return html


def render_normal_table(query_result: Dict[str, Any]) -> str:
    """渲染普通查询结果"""
    # ... 标准表格渲染 ...
    pass


# ============================================
# AI提示词优化建议
# ============================================

MULTI_CURRENCY_PROMPT_EXAMPLES = """
用户输入 -> AI应该生成的BQL:

1. "显示我最近3个月的总支出"
   ✅ 正确:
   SELECT currency, sum(number) AS total
   FROM postings
   WHERE account ~ '^Expenses' AND date >= date_add(today(), -90)
   GROUP BY currency

   ❌ 错误:
   SELECT sum(position) AS total
   FROM postings
   WHERE account ~ '^Expenses'

2. "查看我的午餐支出趋势"
   ✅ 正确:
   SELECT year, month, currency, sum(number) AS total
   FROM postings
   WHERE account ~ '^Expenses:Meal'
   GROUP BY year, month, currency
   ORDER BY year, month

3. "我人民币账户的余额"
   ✅ 正确:
   SELECT account, sum(number) AS balance
   FROM postings
   WHERE account ~ '^Assets' AND currency = 'CNY'
   GROUP BY account
"""


# ============================================
# 配置建议
# ============================================

CONFIGURATION_EXAMPLE = """
# 在项目配置文件中添加

[mirato]
# 主货币 - 所有多币种查询将转换为此货币
operating_currency = CNY

# 是否自动转换多币种查询结果
auto_convert_currency = true

# 汇率更新频率(天)
price_update_frequency = 1

# 支持的货币列表
supported_currencies = CNY, USD, JPY, EUR, GBP, HKD, THB, USDT, BTC
"""

if __name__ == "__main__":
    print("这是一个示例文件,展示如何改进AI助手以支持多币种处理")
    print("请参考 MULTI_CURRENCY_SOLUTION.md 了解完整方案")
