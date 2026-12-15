#!/usr/bin/env python3
"""生成前端诊断目录和错误短语补充项，不导入执行器或连接数据库。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / 'frontend/src/generated/task-error-labels.json'
DIAGNOSTIC_TARGET = ROOT / 'frontend/src/generated/task-diagnostic-labels.json'


def compact_error_catalog(errors: dict, diagnostics: dict) -> dict:
    """仅省略前端查找诊断原因或别名时已能得到相同短语的条目。"""
    labels = [errors['fallback']]
    for field in ('codeLabels', 'causeCodeLabels', 'displayCodeLabels', 'categoryLabels'):
        labels.extend(errors[field].values())
    labels.extend(rule['label'] for rule in errors['rules'])
    if any(not value or len(value) > errors['maxLength'] for value in labels):
        raise ValueError('错误短语必须为 1–10 个 Unicode 字符，不能截断原始错误代替分类')

    reasons = diagnostics['reasonLabels']
    shared = {**reasons, **{alias: reasons[code] for alias, code in diagnostics['aliases'].items()}}

    def overrides(entries: dict[str, str]) -> dict[str, str]:
        return {key: label for key, label in entries.items() if shared.get(key) != label}

    # 只折叠完整字面量。范围、通配符、转义等规则按原顺序保留。
    rules = []
    for rule in errors['rules']:
        literal = re.fullmatch(r'\^([a-zA-Z0-9_-]+)\$', rule['pattern'])
        if literal and shared.get(literal[1]) == rule['label']:
            continue
        rules.append(rule)

    return {
        'lookupFields': errors['lookupFields'],
        'codeOverrides': overrides({**errors['codeLabels'], **errors['causeCodeLabels']}),
        'displayOverrides': overrides(errors['displayCodeLabels']),
        'categoryLabels': errors['categoryLabels'],
        'rules': rules,
        'fallback': errors['fallback'],
    }


def rendered_catalogs() -> dict[Path, str]:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from core.operations.diagnostics.catalog import DIAGNOSTIC_OPERATIONS, label_catalog as diagnostic_catalog
    from core.operations.diagnostics.labels import OPERATION_LABELS
    from core.operations.error_labels import label_catalog as error_catalog

    missing = DIAGNOSTIC_OPERATIONS - OPERATION_LABELS.keys()
    if missing:
        raise ValueError('诊断动作缺少中文标签：' + ', '.join(sorted(missing)))
    diagnostics = {**diagnostic_catalog(), 'operationLabels': OPERATION_LABELS}
    catalogs = {TARGET: compact_error_catalog(error_catalog(), diagnostics), DIAGNOSTIC_TARGET: diagnostics}
    return {path: json.dumps(catalog, ensure_ascii=False, indent=2) + '\n' for path, catalog in catalogs.items()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='只验证已提交目录与源文件一致')
    args = parser.parse_args()
    for path, content in rendered_catalogs().items():
        if args.check:
            if not path.is_file() or path.read_text(encoding='utf-8') != content:
                print(f'{path.relative_to(ROOT)} 有漂移，请运行 python3 tools/maintenance/generate_task_error_labels.py')
                return 1
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8')
            print(f'已生成 {path.relative_to(ROOT)}')
    if args.check:
        print('任务错误短语目录一致')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
