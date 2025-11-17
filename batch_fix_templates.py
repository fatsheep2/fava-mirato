#!/usr/bin/env python3
"""批量修复模板 - 多币种和其他问题"""

import json
from pathlib import Path
import re

# 模板目录
TEMPLATES_DIR = Path("fava_mirato/data/templates")

# BQL修复规则
def fix_bql(bql: str, query_name: str) -> str:
    """修复BQL查询"""

    # 1. 修复 sum(position) -> sum(number) 并添加 GROUP BY currency
    if 'sum(position)' in bql:
        # 替换为 sum(number)
        bql = bql.replace('sum(position)', 'sum(number)')

        # 检查是否已有 GROUP BY
        if 'GROUP BY' in bql.upper():
            # 在现有 GROUP BY 后添加 currency
            if 'currency' not in bql:
                bql = re.sub(
                    r'GROUP BY\s+(.+?)(\s+ORDER|\s+LIMIT|\s*$)',
                    r'GROUP BY \1, currency\2',
                    bql,
                    flags=re.IGNORECASE
                )
        else:
            # 添加 GROUP BY currency
            # 在 WHERE 之后但在 ORDER/LIMIT 之前添加
            if 'WHERE' in bql.upper():
                bql = re.sub(
                    r'(WHERE\s+.+?)(\s+ORDER|\s+LIMIT|\s*$)',
                    r'\1 GROUP BY currency\2',
                    bql,
                    flags=re.IGNORECASE
                )
            else:
                bql = re.sub(
                    r'(FROM\s+\w+)(\s+ORDER|\s+LIMIT|\s*$)',
                    r'\1 GROUP BY currency\2',
                    bql,
                    flags=re.IGNORECASE
                )

    # 2. 修复错误的日期逻辑
    # month >= month(today()) - 3 -> date >= date_add(today(), -90)
    if 'month >= month(today())' in bql:
        bql = re.sub(
            r'AND\s+year\s*=\s*year\(today\(\)\)\s+AND\s+month\s*>=\s*month\(today\(\)\)\s*-\s*\d+',
            'AND date >= date_add(today(), -90)',
            bql,
            flags=re.IGNORECASE
        )

    # 3. 修复 yearmonth() 函数
    if 'yearmonth(' in bql:
        # 保持year, month分开
        pass

    # 4. 添加 FROM postings (如果缺失)
    if 'FROM' not in bql.upper() and 'SELECT' in bql.upper():
        bql = re.sub(
            r'(SELECT\s+.+?)\s+(WHERE|GROUP)',
            r'\1 FROM postings \2',
            bql,
            flags=re.IGNORECASE
        )

    return bql.strip()


def add_currency_to_columns(columns: list, has_currency_in_query: bool) -> list:
    """在列定义中添加currency列"""
    if has_currency_in_query and 'currency' not in columns:
        # 在account之后添加currency
        if 'account' in columns:
            idx = columns.index('account')
            columns.insert(idx + 1, 'currency')
        else:
            # 在第一列之后添加
            columns.insert(min(1, len(columns)), 'currency')
    return columns


def fix_template_file(filepath: Path, dry_run=False):
    """修复单个模板文件"""

    print(f"\n{'[DRY RUN] ' if dry_run else ''}Processing: {filepath.name}")

    with open(filepath, 'r', encoding='utf-8') as f:
        template = json.load(f)

    changed = False

    # 1. 添加 currency_config (如果没有)
    if 'currency_config' not in template:
        template['currency_config'] = {
            "mode": "hybrid",
            "base_currency": "CNY",
            "show_breakdown": True,
            "show_converted_total": True
        }
        changed = True
        print("  ✓ Added currency_config")

    # 2. 修复查询
    if 'queries' in template:
        for query in template['queries']:
            original_bql = query['bql']
            fixed_bql = fix_bql(original_bql, query['name'])

            if fixed_bql != original_bql:
                query['bql'] = fixed_bql
                changed = True
                print(f"  ✓ Fixed query: {query['name']}")
                print(f"    Before: {original_bql[:60]}...")
                print(f"    After:  {fixed_bql[:60]}...")

    # 3. 修复布局中的表格列定义
    if 'layout' in template:
        for component in template['layout']:
            if component.get('type') == 'table' and 'columns' in component:
                # 检查对应的查询是否包含currency
                query_name = component.get('query')
                if query_name:
                    # 查找对应的查询
                    for query in template.get('queries', []):
                        if query['name'] == query_name:
                            has_currency = 'currency' in query['bql'].lower() and 'group by' in query['bql'].lower()
                            if has_currency:
                                original_cols = component['columns'].copy()
                                component['columns'] = add_currency_to_columns(component['columns'], True)
                                if component['columns'] != original_cols:
                                    changed = True
                                    print(f"  ✓ Fixed table columns for: {query_name}")
                            break

    # 4. 升级版本号
    if changed and 'version' in template:
        try:
            version_parts = template['version'].split('.')
            major = int(version_parts[0])
            template['version'] = f"{major + 1}.0.0"
            print(f"  ✓ Version bumped to: {template['version']}")
        except:
            pass

    # 5. 保存文件
    if changed and not dry_run:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(template, f, indent=2, ensure_ascii=False)
        print(f"  ✅ Saved: {filepath.name}")
    elif changed:
        print(f"  🔍 Would save: {filepath.name} (dry run)")
    else:
        print(f"  ℹ️  No changes needed")

    return changed


def main():
    """批量修复所有模板"""

    import sys

    print("=" * 70)
    print("批量修复模板 - 多币种和BQL问题")
    print("=" * 70)

    # 获取所有模板文件
    template_files = list(TEMPLATES_DIR.glob("*.json"))

    # 排除AI助手模板(它是交互式的,不需要修复)
    template_files = [f for f in template_files if 'ai-assistant' not in str(f)]

    print(f"\n找到 {len(template_files)} 个模板文件需要处理")

    # 检查命令行参数
    dry_run = True
    if len(sys.argv) > 1 and sys.argv[1] == '--execute':
        dry_run = False

    if dry_run:
        print("\n🔍 DRY RUN 模式 - 只显示将要进行的更改\n")
    else:
        print("\n✅ 执行模式 - 将直接修改文件\n")

    # 处理每个文件
    fixed_count = 0
    for filepath in sorted(template_files):
        if fix_template_file(filepath, dry_run=dry_run):
            fixed_count += 1

    print("\n" + "=" * 70)
    print(f"完成! 共处理 {len(template_files)} 个文件, {fixed_count} 个需要修复")
    print("=" * 70)

    if dry_run and fixed_count > 0:
        print("\n要执行实际修复,请运行: python3 batch_fix_templates.py")
        print("然后输入 'y' 确认")


if __name__ == "__main__":
    main()
