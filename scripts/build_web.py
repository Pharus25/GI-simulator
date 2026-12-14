"""Package the engine for the browser frontend into web/public/py/: a wheel, the game-data archive and catalog.json.
Also downloads icons of the supported characters, weapons and artifact sets, the run panel's Escoffier
stickers and her namecard into web/public/icons/ (only the missing ones; needs Pillow).

Run before `npm run dev` / `npm run build` in web/ (the npm scripts call it):
    ~/miniconda3/envs/py312/bin/python scripts/build_web.py

The wheel is written directly (no setuptools build), so nothing is left behind in the checkout. It contains the
same files as the setuptools package data in pyproject.toml and declares the same dependencies, so micropip
installs enka and pydantic from PyPI / the Pyodide index.
"""
import base64
import hashlib
import json
import io
import tomllib
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'src' / 'gi_simulator'
GENSHINDB = ROOT / 'assets' / 'genshindb'
OUT = ROOT / 'web' / 'public' / 'py'
ICONS = ROOT / 'web' / 'public' / 'icons'
# genshin-db gives each in-game icon's file name; its mihoyo_* links are missing for newer entries.
ICON_URL = 'https://enka.network/ui/{}.png'
# genshin-db's image list lags behind new characters; Enka's character data (by id) names their side icon instead.
ENKA_CHARACTERS = ROOT / '.enka_py' / 'assets' / 'characters.json'
# Catalog list -> (folder, genshin-db image file, file-name field, size in px). A set uses its flower's icon.
ICON_KINDS = {
    'characters': ('characters', 'characters', 'filename_icon', 128),
    'weapons': ('weapons', 'weapons', 'filename_icon', 96),
    'artifact_sets': ('sets', 'artifacts', 'filename_flower', 96),
}
# Escoffier stickers from 「派蒙的画作第41弹」 (version 5.6), as hosted by Miyoushe's emoticon list
# (bbs-api.miyoushe.com/misc/api/emoticon_set?gids=2, set 原神官方). 144px transparent PNGs.
STICKERS = {
    'happy': 'https://bbs-static.miyoushe.com/static/2025/05/14/9cb4c9aa1bd274f620f6ad302cbc245f_3499379776718878120.png',  # 真不错
    'puzzled': 'https://bbs-static.miyoushe.com/static/2025/05/14/e8a46f1c5bec3b1e894f115878ec05d1_9059659655475951589.png',  # 错了吧
    'cooking': 'https://bbs-static.miyoushe.com/static/2025/05/14/feaa113638ab6718254300ee2d82377f_4260886150667123269.png',  # “恶魔”主厨
    'relaxed': 'https://bbs-static.miyoushe.com/static/2025/05/14/0dcea10cf577cee5e99e62f57a927963_5622205962187096787.png',  # 享受
}
# Escoffier's namecard, in two shapes: the full card (an ice swan with ice knives) behind the run panel's header,
# and the strip (_Alpha, which fades out to the left; its rounded right end is cropped off) beside the report title.
# Name -> (in-game file name, crop the rounded right end, width to scale to or None to keep the size).
BANNERS = {
    'escoffier-card': ('UI_NameCardPic_Escoffier_P', False, 680),
    'escoffier-strip': ('UI_NameCardPic_Escoffier_Alpha', True, None),
}
# Images are not read by the engine.
SKIPPED_ASSET_DIRS = {'image'}


def _package_files():
    for path in sorted(PACKAGE.rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts:
            continue
        relative = path.relative_to(PACKAGE)
        if (path.suffix == '.py' or relative.as_posix() == 'py.typed'
                or (relative.parts[0] == 'data' and len(relative.parts) == 2 and path.suffix == '.json')
                or (relative.parts[0] == 'skills' and len(relative.parts) == 3 and path.name == 'timings.json')):
            yield path, 'gi_simulator/' + relative.as_posix()


def _record_line(name, data):
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=').decode()
    return f'{name},sha256={digest},{len(data)}'


def build_wheel():
    project = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']
    name, version = project['name'].replace('-', '_'), project['version']
    dist_info = f'{name}-{version}.dist-info'
    metadata = '\n'.join(['Metadata-Version: 2.1', f'Name: {project["name"]}', f'Version: {version}',
                          f'Requires-Python: {project["requires-python"]}',
                          *(f'Requires-Dist: {dependency}' for dependency in project['dependencies'])]) + '\n'
    wheel_meta = 'Wheel-Version: 1.0\nGenerator: scripts/build_web.py\nRoot-Is-Purelib: true\nTag: py3-none-any\n'
    target = OUT / f'{name}-{version}-py3-none-any.whl'
    records = []
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        entries = [(arcname, path.read_bytes()) for path, arcname in _package_files()]
        entries += [(f'{dist_info}/METADATA', metadata.encode()), (f'{dist_info}/WHEEL', wheel_meta.encode())]
        for arcname, data in entries:
            info = zipfile.ZipInfo(arcname, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
            records.append(_record_line(arcname, data))
        records.append(f'{dist_info}/RECORD,,')
        archive.writestr(zipfile.ZipInfo(f'{dist_info}/RECORD', date_time=(2020, 1, 1, 0, 0, 0)),
                         '\n'.join(records) + '\n')
    return target


def build_assets():
    if not (GENSHINDB / 'stats' / 'characters.json').is_file():
        raise SystemExit(f'Missing {GENSHINDB}; run python scripts/update_game_data.py --skip-enka first')
    target = OUT / 'assets.zip'
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(GENSHINDB.rglob('*')):
            relative = path.relative_to(GENSHINDB)
            if path.is_file() and relative.parts[0] not in SKIPPED_ASSET_DIRS and path.name != '.DS_Store':
                info = zipfile.ZipInfo('genshindb/' + relative.as_posix(), date_time=(2020, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, path.read_bytes())
    return target


def build_catalog():
    """Character/weapon/set lists for the page, so the editor works before the engine finishes loading."""
    import sys
    sys.path.insert(0, str(ROOT / 'src'))
    from gi_simulator import web
    data = json.loads(web.catalog())
    if not data.pop('ok'):
        raise SystemExit(f'catalog failed: {data["error"]}')
    target = OUT / 'catalog.json'
    target.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    return target


def _enka_character_icons():
    """Character id -> icon file name, from the side icon Enka's data names (UI_AvatarIcon_Side_X -> UI_AvatarIcon_X)."""
    if not ENKA_CHARACTERS.is_file():
        return {}
    icons = {}
    for character_id, entry in json.loads(ENKA_CHARACTERS.read_text(encoding='utf-8')).items():
        side = entry.get('SideIconName', '')
        if side.startswith('/ui/UI_AvatarIcon_Side_'):
            icons[character_id] = Path(side).stem.replace('_Side_', '_', 1)
    return icons


def build_icons(catalog):
    """Save each catalog entry's icon as icons/<folder>/<key>.webp; the page shows text only when one is missing."""
    try:
        from PIL import Image
    except ImportError:
        print('Pillow not installed; skipping icons')
        return
    from gi_simulator.catalog.travelers import FORMS, LUMINE
    enka_icons = _enka_character_icons()
    for kind, (folder, source, field, size) in ICON_KINDS.items():
        keys = [entry['key'] for entry in catalog[kind]]
        ids = {entry['key']: str(entry.get('id')) for entry in catalog[kind]}
        directory = ICONS / folder
        directory.mkdir(parents=True, exist_ok=True)
        names = json.loads((GENSHINDB / 'image' / f'{source}.json').read_text(encoding='utf-8'))
        fetched, failed = 0, []
        for key in keys:
            target = directory / f'{key}.webp'
            if target.is_file():
                continue
            record = LUMINE if kind == 'characters' and key in FORMS else key  # 旅行者各元素共用荧的头像。
            filename = names.get(record, {}).get(field)
            if not filename and kind == 'characters':
                filename = enka_icons.get(ids[key])
            if not filename:
                failed.append(f'{key} (no {field} in genshin-db)')
                continue
            request = urllib.request.Request(ICON_URL.format(filename), headers={'User-Agent': 'GI-simulator'})
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    image = Image.open(io.BytesIO(response.read())).convert('RGBA')
            except OSError as error:
                failed.append(f'{key} ({error})')
                continue
            image.thumbnail((size, size), Image.LANCZOS)
            image.save(target, 'WEBP', quality=88, method=6)
            fetched += 1
        total = sum(path.stat().st_size for path in directory.glob('*.webp'))
        print(f'{directory.relative_to(ROOT)}/  {len(keys) - len(failed)} icons ({fetched} new), {total / 1024:.0f} KiB')
        for item in failed:
            print(f'  missing icon: {item}')


def build_stickers():
    """Save the run panel's stickers as icons/stickers/<mood>.webp; the panel shows none when one is missing."""
    try:
        from PIL import Image
    except ImportError:
        print('Pillow not installed; skipping stickers')
        return
    directory = ICONS / 'stickers'
    directory.mkdir(parents=True, exist_ok=True)
    fetched = 0
    for mood, url in STICKERS.items():
        target = directory / f'{mood}.webp'
        if target.is_file():
            continue
        request = urllib.request.Request(url, headers={'User-Agent': 'GI-simulator'})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                image = Image.open(io.BytesIO(response.read())).convert('RGBA')
        except OSError as error:
            print(f'  missing sticker: {mood} ({error})')
            continue
        image.save(target, 'WEBP', quality=90, method=6)
        fetched += 1
    count = len(list(directory.glob('*.webp')))
    print(f'{directory.relative_to(ROOT)}/  {count} stickers ({fetched} new)')


def build_banners():
    """Save the namecard images as icons/banner/<name>.webp; the page stays plain where one is missing."""
    try:
        from PIL import Image
    except ImportError:
        print('Pillow not installed; skipping banners')
        return
    directory = ICONS / 'banner'
    directory.mkdir(parents=True, exist_ok=True)
    for name, (filename, crop_end, width) in BANNERS.items():
        target = directory / f'{name}.webp'
        if target.is_file():
            continue
        request = urllib.request.Request(ICON_URL.format(filename), headers={'User-Agent': 'GI-simulator'})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                image = Image.open(io.BytesIO(response.read())).convert('RGBA')
        except OSError as error:
            print(f'  missing banner: {name} ({error})')
            continue
        if crop_end:
            image = image.crop((0, 0, image.width - image.height // 2, image.height))
        if width:
            image = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
        image.save(target, 'WEBP', quality=82, method=6)
        print(f'{target.relative_to(ROOT)}  {target.stat().st_size / 1024:.0f} KiB')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for stale in OUT.glob('*.whl'):
        stale.unlink()
    files = [build_wheel(), build_assets()]
    catalog = build_catalog()
    manifest = {'wheel': files[0].name, 'assets': files[1].name,
                'version': hashlib.sha256(b''.join(path.read_bytes() for path in files)).hexdigest()[:12]}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    build_icons(json.loads(catalog.read_text(encoding='utf-8')))
    build_stickers()
    build_banners()
    for path in [*files, catalog]:
        print(f'{path.relative_to(ROOT)}  {path.stat().st_size / 1024:.0f} KiB')
    print(f'version {manifest["version"]}')


if __name__ == '__main__':
    main()
