"""Update Enka and all upstream character, weapon and artifact JSON data."""

import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

CATEGORIES = ('characters', 'talents', 'constellations', 'weapons', 'artifacts')
DATA_DIRECTORIES = ('ChineseSimplified', 'stats', 'curve', 'image', 'url', 'version', 'index')


def github_json(path):
    request = urllib.request.Request(
        f'https://api.github.com/repos/theBowja/genshin-db/{path}',
        headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'GI-simulator'},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def related_json(path):
    """Select the current locale and related tables, without consulting registrations."""
    parts = path.split('/')
    if any(part in ('', '.', '..') for part in parts) or any(c in path for c in ('\\', ':', '\0')):
        raise ValueError(f'Unsafe upstream data path: {path}')
    if not path.endswith('.json'):
        return False
    if parts[0] == 'ChineseSimplified':
        return len(parts) >= 3 and parts[1] in CATEGORIES
    if parts[0] == 'index':
        return len(parts) == 3 and parts[1] == 'ChineseSimplified' and parts[2][:-5] in CATEGORIES
    return len(parts) == 2 and parts[0] in DATA_DIRECTORIES and parts[1][:-5] in CATEGORIES


def discover_paths(ref):
    """Enumerate complete subtrees; the repository-wide recursive tree is truncated."""
    entries = github_json(f'contents/src/data?ref={ref}')
    directories = {entry['name']: entry['sha'] for entry in entries if entry['type'] == 'dir'}

    def subtree(directory):
        if directory not in directories:
            raise ValueError(f'Missing upstream data directory: {directory}')
        tree = github_json(f'git/trees/{directories[directory]}?recursive=1')
        if tree.get('truncated'):
            raise ValueError(f'Incomplete upstream directory listing: {directory}')
        return [f"{directory}/{entry['path']}" for entry in tree['tree'] if entry['type'] == 'blob']

    with ThreadPoolExecutor(max_workers=7) as pool:
        paths = sorted(path for subtree_paths in pool.map(subtree, DATA_DIRECTORIES)
                       for path in subtree_paths if related_json(path))
    required = {'stats/characters.json', 'stats/talents.json', 'stats/weapons.json',
                'curve/characters.json', 'curve/weapons.json'}
    missing = required.difference(paths)
    if missing:
        raise ValueError(f'Missing upstream numeric tables: {", ".join(sorted(missing))}')
    for category in CATEGORIES:
        if not any(path.startswith(f'ChineseSimplified/{category}/') for path in paths):
            raise ValueError(f'Empty upstream data category: {category}')
    return paths


def download_data(ref):
    paths = discover_paths(ref)
    print(f'Downloading {len(paths)} upstream JSON files', flush=True)

    def fetch(path):
        url = f'https://raw.githubusercontent.com/theBowja/genshin-db/{ref}/src/data/{path}'
        with urllib.request.urlopen(url, timeout=60) as response:
            raw = response.read()
        # Unimplemented entries also need valid JSON before anything is installed.
        json.loads(raw)
        return path, raw, dict(path=path, url=url, sha256=hashlib.sha256(raw).hexdigest())

    downloads = {}
    sources = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for path, raw, source in pool.map(fetch, paths):
            downloads[path] = raw
            sources.append(source)
            if len(downloads) % 50 == 0 or len(downloads) == len(paths):
                print(f'Downloaded {len(downloads)}/{len(paths)} JSON files', flush=True)
    return downloads, sources


def update_enka():
    """Upgrade Enka in this interpreter using the project's dependency constraint."""
    project = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))
    requirement = next(item for item in project['project']['dependencies']
                       if re.match(r'^enka\b', item, re.IGNORECASE))
    print(f'Updating {requirement} using {sys.executable}', flush=True)
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--upgrade', requirement], check=True)


async def update_enka_assets():
    """Refresh Genshin assets using the upgraded Enka client."""
    from enka import GenshinClient

    print('Updating Enka Genshin assets', flush=True)
    async with GenshinClient() as client:
        await client.update_assets()
    print('Enka Genshin assets updated', flush=True)


def resolve_ref(ref=None):
    """Resolve main once so all downloaded files use the same commit."""
    if ref is None:
        payload = github_json('commits/main')
        ref = payload.get('sha') if isinstance(payload, dict) else None
    if not isinstance(ref, str) or not re.fullmatch(r'[0-9a-fA-F]{40}', ref):
        raise ValueError('Expected a full 40-character commit SHA')
    return ref.lower()


def validate_data(directory):
    """Check numeric coverage and the mechanics implemented by this simulator."""
    # Import after pip finishes so validation uses the newly installed Enka.
    from gi_simulator.data.upstream import character_properties, validate_skill_arrays, read_character_data, read_skill_parameters
    from gi_simulator.extensions.registry import characters, resolve
    from gi_simulator.data.artifacts import validate_artifact_data
    from gi_simulator.data.weapons import validate_weapon_data
    from gi_simulator.data.constellations import validate_constellation_data

    registrations = characters()
    for module in registrations.values():
        if module.validate_data is not None:
            resolve(module.validate_data)(directory)
    validate_artifact_data(directory)
    validate_weapon_data(directory)
    validate_constellation_data(directory)
    data = read_character_data(directory)
    for character in registrations:
        validate_skill_arrays(read_skill_parameters(character, directory))
    for key in data['characters']:
        for level, ascension in ((1, 0), (20, 0), (20, 1), (40, 2), (90, 6), (100, 6)):
            character_properties(data, key, level, ascension)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--genshindb-ref', help='Pin a full commit SHA; default: latest main commit')
    parser.add_argument('--output', type=Path, default=None)
    parser.add_argument('--skip-enka', action='store_true', help='Only update genshin-db data')
    args = parser.parse_args()
    try:
        args.genshindb_ref = resolve_ref(args.genshindb_ref)
    except (OSError, ValueError) as exc:
        parser.error(f'Cannot resolve genshin-db version: {exc}')
    print(f'Using genshin-db commit {args.genshindb_ref}', flush=True)
    if not args.skip_enka:
        try:
            update_enka()
        except (OSError, subprocess.CalledProcessError) as exc:
            parser.error(f'Cannot update Enka; genshin-db files have not been changed: {exc}')
        try:
            asyncio.run(update_enka_assets())
        except Exception as exc:
            parser.error(f'Cannot update Enka assets; genshin-db files have not been changed: {exc}')
    from gi_simulator.data.paths import genshindb_directory
    from gi_simulator.data import clear_data_cache

    args.output = args.output or genshindb_directory()
    try:
        downloads, sources = download_data(args.genshindb_ref)
    except (OSError, ValueError) as exc:
        parser.error(f'Cannot download genshin-db; installed files have not been changed: {exc}')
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
        try:
            validate_data(stage)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            parser.error(f'Cannot validate genshin-db; installed files have not been changed: {exc}')
        for path in [*downloads, 'manifest.json']:
            destination = args.output / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            (stage / path).replace(destination)
    clear_data_cache()
    print(f'Downloaded {len(downloads)} native JSON files to {args.output}')


if __name__ == '__main__':
    main()
