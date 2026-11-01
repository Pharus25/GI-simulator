"""Update Enka and download validated native genshin-db JSON files."""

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
    parser.add_argument('--output', type=Path, default=None)
    parser.add_argument('--skip-enka', action='store_true', help='Only update genshin-db data')
    args = parser.parse_args()
    try:
        args.genshindb_ref = resolve_ref(args.genshindb_ref)
    except (OSError, ValueError) as exc:
        parser.error(f'Cannot resolve genshin-db version: {exc}')
    print(f'Using genshin-db commit {args.genshindb_ref}')
    if not args.skip_enka:
        try:
            update_enka()
        except (OSError, subprocess.CalledProcessError) as exc:
            parser.error(f'Cannot update Enka; genshin-db files have not been changed: {exc}')
        try:
            asyncio.run(update_enka_assets())
        except Exception as exc:
            parser.error(f'Cannot update Enka assets; genshin-db files have not been changed: {exc}')
    # Import after pip finishes so validation uses the newly installed Enka.
    from gi_simulator.data.upstream import character_properties, validate_skill_arrays, read_character_data, read_skill_parameters
    from gi_simulator.extensions.registry import characters, resolve
    CHARACTER_SKILLS = characters()
    from gi_simulator.data.paths import genshindb_directory
    from gi_simulator.data import clear_data_cache
    from gi_simulator.data.artifacts import ARTIFACT_SETS, validate_artifact_data
    from gi_simulator.data.weapons import weapon_paths, validate_weapon_data
    WEAPON_PATHS = weapon_paths()
    from gi_simulator.data.constellations import constellation_paths, validate_constellation_data
    CONSTELLATION_PATHS = constellation_paths()

    args.output = args.output or genshindb_directory()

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
    for path in WEAPON_PATHS:
        get(path)
    for path in CONSTELLATION_PATHS:
        get(path)
    for character in CHARACTER_SKILLS:
        get(f'ChineseSimplified/talents/{character}.json')
    for artifact_set in ARTIFACT_SETS:
        get(f'ChineseSimplified/artifacts/{artifact_set}.json')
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
        for module in CHARACTER_SKILLS.values():
            if module.validate_data is not None:
                resolve(module.validate_data)(stage)
        validate_artifact_data(stage)
        validate_weapon_data(stage)
        validate_constellation_data(stage)
        data = read_character_data(stage)
        for character in CHARACTER_SKILLS:
            validate_skill_arrays(read_skill_parameters(character, stage))
        for key in data['characters']:
            for level, ascension in ((1, 0), (20, 0), (20, 1), (40, 2), (90, 6), (100, 6)):
                character_properties(data, key, level, ascension)
        for path in [*downloads, 'manifest.json']:
            destination = args.output / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            (stage / path).replace(destination)
    clear_data_cache()
    print(f'Downloaded {len(downloads)} native JSON files to {args.output}')


if __name__ == '__main__':
    main()
