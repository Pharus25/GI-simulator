"""Generate the mechanism index from registered declarations.

Run from the repository root: python scripts/generate_mechanism_docs.py [--check]
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from gi_simulator import list_mechanisms


def cell(value: str) -> str:
    return value.replace('|', '\\|').replace('\n', ' ')


def render() -> str:
    groups = defaultdict(list)
    for rule in list_mechanisms():
        groups[rule.source].append(rule)
    lines = [
        '# 机制索引', '',
        '此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 '
        '`definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。', '',
        '条件与结果列用于阅读，实际执行以链接的函数为准。'
        '运行轨迹用相同的机制标识关联此目录，详见 [解释与追踪](explanation.md)。', '',
    ]
    for source, rules in groups.items():
        lines += [f'## {source}', '', '| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |',
                  '| --- | --- | --- | --- | --- |']
        for rule in rules:
            module, name = rule.implementation.split(':', 1)
            path = '../src/' + module.replace('.', '/') + '.py'
            lines.append('| ' + ' | '.join([
                f'`{cell(rule.id)}`<br>{cell(rule.name)}', cell(rule.phase),
                cell(rule.condition), cell(rule.effect), f'[{name}]({path})',
            ]) + ' |')
        lines.append('')
    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    output = ROOT / 'docs' / 'mechanisms.md'
    content = render()
    if args.check:
        if not output.exists() or output.read_text(encoding='utf-8') != content:
            print('机制文档未同步，请运行 python scripts/generate_mechanism_docs.py', file=sys.stderr)
            return 1
    else:
        output.write_text(content, encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
