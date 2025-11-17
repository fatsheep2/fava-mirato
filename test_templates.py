#!/usr/bin/env python3
"""测试修复后的模板 - 验证BQL查询和配置正确性"""

import json
from pathlib import Path
import re

TEMPLATES_DIR = Path("fava_mirato/data/templates")

def test_template(filepath: Path):
    """测试单个模板"""

    with open(filepath, 'r', encoding='utf-8') as f:
        template = json.load(f)

    issues = []

    # 1. 检查currency_config
    if 'currency_config' not in template:
        if 'ai-assistant' not in template['id']:  # AI助手例外
            issues.append("❌ 缺少 currency_config")

    # 2. 检查所有查询
    for query in template.get('queries', []):
        bql = query['bql']
        name = query['name']

        # 检查是否还有sum(position)
        if 'sum(position)' in bql:
            issues.append(f"❌ 查询 '{name}' 仍使用 sum(position)")

        # 检查是否缺少FROM postings
        if 'SELECT' in bql.upper() and 'FROM' not in bql.upper():
            issues.append(f"⚠️  查询 '{name}' 缺少 FROM 子句")

        # 检查日期逻辑
        if 'month >= month(today())' in bql:
            issues.append(f"❌ 查询 '{name}' 有错误的日期逻辑")

        # 检查是否有GROUP BY currency
        has_sum_number = 'sum(number)' in bql
        has_group_by = 'GROUP BY' in bql.upper()

        if has_sum_number and has_group_by and 'currency' not in bql:
            # 某些聚合查询可能不需要currency
            if 'count' not in bql.lower() and 'max(' not in bql.lower():
                issues.append(f"⚠️  查询 '{name}' 缺少 currency 分组")

    # 3. 检查表格列定义
    for component in template.get('layout', []):
        if component.get('type') == 'table':
            query_name = component.get('query')
            columns = component.get('columns', [])

            # 查找对应的查询
            for query in template.get('queries', []):
                if query['name'] == query_name:
                    # 如果查询有currency,表格也应该有
                    if 'GROUP BY' in query['bql'].upper() and 'currency' in query['bql'].lower():
                        if 'currency' not in columns:
                            issues.append(f"⚠️  表格 '{query_name}' 缺少 currency 列")
                    break

    return issues

def main():
    """测试所有模板"""

    print("=" * 70)
    print("模板测试报告")
    print("=" * 70)

    template_files = sorted(TEMPLATES_DIR.glob("*.json"))

    total_issues = 0
    templates_with_issues = []

    for filepath in template_files:
        issues = test_template(filepath)

        if issues:
            total_issues += len(issues)
            templates_with_issues.append(filepath.name)
            print(f"\n📄 {filepath.name}")
            for issue in issues:
                print(f"  {issue}")
        else:
            print(f"\n✅ {filepath.name} - 通过所有检查")

    print("\n" + "=" * 70)
    print(f"测试完成!")
    print(f"  总模板数: {len(template_files)}")
    print(f"  有问题的模板: {len(templates_with_issues)}")
    print(f"  发现的问题总数: {total_issues}")
    print("=" * 70)

    if templates_with_issues:
        print(f"\n⚠️  以下模板需要注意:")
        for name in templates_with_issues:
            print(f"  - {name}")
        return 1
    else:
        print("\n🎉 所有模板都通过了检查!")
        return 0

if __name__ == "__main__":
    exit(main())
