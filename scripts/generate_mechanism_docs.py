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
        lines.append('')
        documents[Path(folders[kind]) / f'{key}.md'] = '\n'.join(lines)
    return documents


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    directory = ROOT / 'docs'
    documents = {directory / path: content for path, content in render().items()}
    # docs/ holds only generated files: the three mechanism-reference directories
    # belong to this generator; hand-written guides live in the repository root.
    generated = {path for folder in ('characters', 'weapons', 'artifacts')
                 for path in (directory / folder).glob('*.md')}
    stale = generated - documents.keys()
    if args.check:
        if stale or any(not path.exists() or path.read_text(encoding='utf-8') != content
                        for path, content in documents.items()):
            print('机制文档未同步，请运行 python scripts/generate_mechanism_docs.py', file=sys.stderr)
            return 1
    else:
        for path, content in documents.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8')
        # Remove references to deleted registrations inside owned directories.
        for path in stale:
            path.unlink()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
