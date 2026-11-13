"""Generate the mechanism references grouped by character, weapon and artifact.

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


def render() -> dict[Path, str]:
    groups = defaultdict(list)
    for rule in list_mechanisms():
        groups[rule.source].append(rule)
    documents = {}
    folders = {'character': 'characters', 'weapon': 'weapons', 'artifact': 'artifacts'}
    for source, rules in groups.items():
        kind, key = source.split(':', 1)
        lines = [
            f'# {source} 机制', '',
            '此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 '
            '`definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。', '',
            '条件与结果列用于阅读，实际执行以链接的函数为准。'
            '运行轨迹使用相同的机制标识。', '',
            '| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |',
            '| --- | --- | --- | --- | --- |',
        ]
        for rule in rules:
            module, name = rule.implementation.split(':', 1)
            path = '../../src/' + module.replace('.', '/') + '.py'
            lines.append('| ' + ' | '.join([
                f'`{cell(rule.id)}`<br>{cell(rule.name)}', cell(rule.phase),
                cell(rule.condition), cell(rule.effect), f'[{name}]({path})',
            ]) + ' |')
        from gi_simulator.battle.coverage import ADAPTERS
        if source in ADAPTERS:
            trigger,lifetime,tests=ADAPTERS[source]
            lines.extend(['', '## 按帧战斗适配', '',
                '时序入口：[`simulate_battle`](../../src/gi_simulator/battle/runtime.py)。'
                '数值规则继续复用上表函数；自动条件与到期在 '
                '[adapters.py](../../src/gi_simulator/battle/adapters.py) 处理。', '',
                '| 机制 | 触发来源 | 状态变化 | 生命周期 | 对应验证 |',
                '| --- | --- | --- | --- | --- |'])
            for rule in rules:
                lines.append('| ' + ' | '.join([f'`{cell(rule.id)}`',cell(trigger),cell(rule.effect),
                    cell(lifetime),f'[test_battle.py](../../tests/test_battle.py): {cell(tests)}']) + ' |')
        lines.append('')
        documents[Path(folders[kind]) / f'{key}.md'] = '\n'.join(lines)
    return documents


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    directory = ROOT / 'docs'
    documents = {directory / path: content for path, content in render().items()}
    stale = set(directory.rglob('*.md')) - documents.keys()
    if args.check:
        if stale or any(not path.exists() or path.read_text(encoding='utf-8') != content
                        for path, content in documents.items()):
            print('机制文档未同步，请运行 python scripts/generate_mechanism_docs.py', file=sys.stderr)
            return 1
    else:
        for path, content in documents.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8')
        # docs/ is exclusively generated; remove references to deleted registrations.
        for path in stale:
            path.unlink()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
