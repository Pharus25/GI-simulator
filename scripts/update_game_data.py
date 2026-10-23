"""Download and validate native genshin-db JSON files without merging them."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from gi_simulator.data.upstream import character_properties, validate_skill_arrays, read_character_data, read_skill_parameters

from gi_simulator.data.skill_rules import SKILL_RULES, skill_definition

def resolve_ref(ref=None):
    """Resolve main once so all downloaded files use the same commit."""
    if ref is None:
        request = urllib.request.Request(
            'https://api.github.com/repos/theBowja/genshin-db/commits/main',
            headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'GI-simulator'},
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.load(response)
        ref = payload.get('sha') if isinstance(payload, dict) else None
    if not isinstance(ref, str) or not re.fullmatch(r'[0-9a-fA-F]{40}', ref):
        raise ValueError('Expected a full 40-character commit SHA')
    return ref.lower()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--genshindb-ref', help='Pin a full commit SHA; default: latest main commit')
    parser.add_argument('--output', type=Path, default=ROOT / 'src/gi_simulator/data/genshindb')
    args = parser.parse_args()
    try:
        args.genshindb_ref = resolve_ref(args.genshindb_ref)
    except (OSError, ValueError) as exc:
        parser.error(f'Cannot resolve genshin-db version: {exc}')
    print(f'Using genshin-db commit {args.genshindb_ref}')
    sources = []
    downloads = {}

    def fetch(path):
        url = f'https://raw.githubusercontent.com/theBowja/genshin-db/{args.genshindb_ref}/src/data/{path}'
        with urllib.request.urlopen(url, timeout=60) as response:
            raw = response.read()
        return path, raw, dict(path=path, url=url, sha256=hashlib.sha256(raw).hexdigest())

    def get(path):
        path, raw, source = fetch(path)
        sources.append(source)
        downloads[path] = raw
        return json.loads(raw)

    stats = get('stats/characters.json')
    get('curve/characters.json')
    get('stats/talents.json')
    for character in SKILL_RULES:
        get(f'ChineseSimplified/talents/{character}.json')
    names = sorted(stats)
    with ThreadPoolExecutor(max_workers=6) as pool:
        metadata = list(pool.map(fetch, [f'ChineseSimplified/characters/{name}.json' for name in names]))
    for path, raw, source in metadata:
        downloads[path] = raw
        sources.append(source)
    # Download and validate everything before replacing any installed file.
    args.output = args.output.resolve()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='genshindb-', dir=args.output.parent) as staging:
        stage = Path(staging)
        for path, raw in downloads.items():
            destination = stage / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(raw)
        (stage / 'manifest.json').write_text(json.dumps(
            dict(repository='theBowja/genshin-db', ref=args.genshindb_ref, sources=sources),
            ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        for character, rules in SKILL_RULES.items():
            for name in rules:
                skill_definition(stage, character, name)
        data = read_character_data(stage)
        validate_skill_arrays(read_skill_parameters('escoffier', stage))
        for key in data['characters']:
            for level, ascension in ((1, 0), (20, 0), (20, 1), (40, 2), (90, 6), (100, 6)):
                character_properties(data, key, level, ascension)
        for path in [*downloads, 'manifest.json']:
            destination = args.output / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            (stage / path).replace(destination)
    print(f'Downloaded {len(downloads)} native JSON files to {args.output}')


if __name__ == '__main__':
    main()
