import io
import json
import subprocess
from urllib.error import URLError

import pytest

from scripts import update_game_data as updater


def test_enka_assets_client_is_closed_on_failure(monkeypatch):
    import enka
    events = []
    class Client:
        async def __aenter__(self):
            events.append('open')
            return self

        async def update_assets(self):
            events.append('update')
            raise RuntimeError('download failed')

        async def __aexit__(self, *args):
            events.append('close')

    monkeypatch.setattr(enka, 'GenshinClient', Client)
    with pytest.raises(RuntimeError, match='download failed'):
        updater.asyncio.run(updater.update_enka_assets())
    assert events == ['open', 'update', 'close']


def test_assets_failure_stops_after_upgrade_before_data_download(monkeypatch):
    events = []
    monkeypatch.setattr(updater, 'resolve_ref', lambda ref: 'ab' * 20)
    monkeypatch.setattr(updater, 'update_enka', lambda: events.append('upgrade'))
    async def fail_assets():
        events.append('assets')
        raise RuntimeError('download failed')
    monkeypatch.setattr(updater, 'update_enka_assets', fail_assets)
    monkeypatch.setattr(updater.urllib.request, 'urlopen', lambda *a, **k: pytest.fail('Unexpected download'))
    monkeypatch.setattr(updater.sys, 'argv', ['update_game_data.py'])
    with pytest.raises(SystemExit) as exc:
        updater.main()
    assert exc.value.code == 2
    assert events == ['upgrade', 'assets']


def test_enka_upgrade_uses_current_python_and_project_constraint(monkeypatch, tmp_path):
    (tmp_path / 'pyproject.toml').write_text(
        '[project]\ndependencies = ["enka>=2.8,<3"]\n', encoding='utf-8')
    monkeypatch.setattr(updater, 'ROOT', tmp_path)
    calls = []
    monkeypatch.setattr(updater.subprocess, 'run', lambda *args, **kwargs: calls.append((args, kwargs)))
    updater.update_enka()
    assert calls == [(([updater.sys.executable, '-m', 'pip', 'install', '--upgrade', 'enka>=2.8,<3'],), {'check': True})]


def test_enka_failure_stops_before_downloading_data(monkeypatch, tmp_path):
    marker = tmp_path / 'manifest.json'
    marker.write_text('existing data', encoding='utf-8')
    monkeypatch.setattr(updater, 'resolve_ref', lambda ref: 'ab' * 20)
    def failed_upgrade():
        raise subprocess.CalledProcessError(1, ['pip'])
    monkeypatch.setattr(updater, 'update_enka', failed_upgrade)
    monkeypatch.setattr(updater.urllib.request, 'urlopen', lambda *a, **k: pytest.fail('Unexpected download'))
    monkeypatch.setattr(updater.sys, 'argv', ['update_game_data.py', '--output', str(tmp_path)])
    with pytest.raises(SystemExit) as exc:
        updater.main()
    assert exc.value.code == 2
    assert marker.read_text(encoding='utf-8') == 'existing data'


def test_latest_main_resolves_to_exact_sha(monkeypatch):
    sha = 'ab' * 20
    requests = []
    def fetch(request, **kwargs):
        requests.append(request.full_url)
        return io.BytesIO(json.dumps({'sha': sha}).encode())
    monkeypatch.setattr(updater.urllib.request, 'urlopen', fetch)
    assert updater.resolve_ref() == sha
    assert requests == ['https://api.github.com/repos/theBowja/genshin-db/commits/main']


def test_explicit_sha_does_not_request_latest(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail('Pinned version should not query GitHub')
    monkeypatch.setattr(updater.urllib.request, 'urlopen', unexpected)
    assert updater.resolve_ref('AB' * 20) == 'ab' * 20
    with pytest.raises(ValueError):
        updater.resolve_ref('short-sha')


@pytest.mark.parametrize('payload', [{}, {'sha': 'main'}, {'sha': None}, []])
def test_invalid_latest_response_is_rejected(monkeypatch, payload):
    monkeypatch.setattr(updater.urllib.request, 'urlopen',
                        lambda *args, **kwargs: io.BytesIO(json.dumps(payload).encode()))
    with pytest.raises(ValueError):
        updater.resolve_ref()


def test_resolution_failure_leaves_output_untouched(monkeypatch, tmp_path):
    marker = tmp_path / 'manifest.json'
    marker.write_text('existing data', encoding='utf-8')
    def unavailable(*args, **kwargs):
        raise URLError('unavailable')
    monkeypatch.setattr(updater.urllib.request, 'urlopen', unavailable)
    monkeypatch.setattr(updater.sys, 'argv', ['update_game_data.py', '--output', str(tmp_path)])
    with pytest.raises(SystemExit) as exc:
        updater.main()
    assert exc.value.code == 2
    assert marker.read_text(encoding='utf-8') == 'existing data'
    assert list(tmp_path.iterdir()) == [marker]


@pytest.fixture
def upstream_files(monkeypatch):
    files = dict.fromkeys([
        'ChineseSimplified/characters/futurehero.json',
        'ChineseSimplified/talents/futurehero.json',
        'ChineseSimplified/constellations/futurehero.json',
        'ChineseSimplified/weapons/futuresword.json',
        'ChineseSimplified/artifacts/futureset.json',
        'stats/characters.json', 'stats/talents.json', 'stats/weapons.json',
        'curve/characters.json', 'curve/weapons.json',
        'image/characters.json', 'image/talents.json', 'image/constellations.json',
        'image/weapons.json', 'image/artifacts.json',
        'url/characters.json', 'version/artifacts.json',
        'index/ChineseSimplified/characters.json', 'index/ChineseSimplified/weapons.json',
    ], b'{"downloaded": true}')
    unrelated = ['ChineseSimplified/foods/apple.json', 'stats/enemies.json',
                 'image/foods.json', 'index/English/characters.json']
    directories = ('ChineseSimplified', 'stats', 'curve', 'image', 'url', 'version', 'index')

    def github_json(path):
        if path == f'contents/src/data?ref={"ab" * 20}':
            return [{'name': name, 'type': 'dir', 'sha': f'{name}_sha'} for name in directories]
        for directory in directories:
            if path == f'git/trees/{directory}_sha?recursive=1':
                return dict(truncated=False, tree=[
                    {'path': item.removeprefix(f'{directory}/'), 'type': 'blob'}
                    for item in [*files, *unrelated] if item.startswith(f'{directory}/')])
        pytest.fail(f'Unexpected GitHub request: {path}')

    def raw_file(url, **kwargs):
        prefix = f'https://raw.githubusercontent.com/theBowja/genshin-db/{"ab" * 20}/src/data/'
        assert url.startswith(prefix)
        return io.BytesIO(files[url.removeprefix(prefix)])

    monkeypatch.setattr(updater, 'github_json', github_json)
    monkeypatch.setattr(updater.urllib.request, 'urlopen', raw_file)
    return files


def test_discovery_includes_unregistered_entries_and_related_tables(upstream_files, monkeypatch):
    from gi_simulator.extensions import registry

    monkeypatch.setattr(registry, 'characters', lambda: pytest.fail('Download scope must not use registrations'))
    assert updater.discover_paths('ab' * 20) == sorted(upstream_files)


@pytest.mark.parametrize('directory', ['ChineseSimplified', 'index'])
def test_truncated_directory_is_rejected(upstream_files, monkeypatch, directory):
    original = updater.github_json

    def truncated(path):
        result = original(path)
        if path == f'git/trees/{directory}_sha?recursive=1':
            result['truncated'] = True
        return result

    monkeypatch.setattr(updater, 'github_json', truncated)
    with pytest.raises(ValueError, match='Incomplete upstream directory listing'):
        updater.discover_paths('ab' * 20)


@pytest.mark.parametrize('missing', ['stats/weapons.json', 'ChineseSimplified/artifacts/futureset.json'])
def test_incomplete_download_scope_is_rejected(upstream_files, missing):
    del upstream_files[missing]
    with pytest.raises(ValueError, match='Missing upstream numeric tables|Empty upstream data category'):
        updater.discover_paths('ab' * 20)


@pytest.mark.parametrize('path', [
    'ChineseSimplified/characters/../../outside.json',
    '/ChineseSimplified/characters/hero.json',
    'ChineseSimplified/characters/C:/outside.json',
    'ChineseSimplified/characters/..\\outside.json',
])
def test_unsafe_upstream_paths_are_rejected(path):
    with pytest.raises(ValueError, match='Unsafe upstream data path'):
        updater.related_json(path)


def test_full_update_installs_all_files_with_provenance(upstream_files, monkeypatch, tmp_path):
    output = tmp_path / 'data'
    output.mkdir()
    marker = output / 'manifest.json'
    marker.write_text('old manifest', encoding='utf-8')
    validated = []

    def validate(stage):
        assert marker.read_text(encoding='utf-8') == 'old manifest'
        for path, raw in upstream_files.items():
            assert (stage / path).read_bytes() == raw
        validated.append(True)

    monkeypatch.setattr(updater, 'validate_data', validate)
    monkeypatch.setattr(updater.sys, 'argv', ['update_game_data.py', '--skip-enka',
                        '--genshindb-ref', 'ab' * 20, '--output', str(output)])
    updater.main()
    assert validated == [True]
    manifest = json.loads(marker.read_text(encoding='utf-8'))
    assert manifest['ref'] == 'ab' * 20
    assert [item['path'] for item in manifest['sources']] == sorted(upstream_files)
    for source in manifest['sources']:
        raw = (output / source['path']).read_bytes()
        assert raw == upstream_files[source['path']]
        assert set(source) == {'path', 'url'}
        assert f'/{"ab" * 20}/src/data/{source["path"]}' in source['url']


@pytest.mark.parametrize('failure', ['invalid_json', 'network', 'validation'])
def test_failed_full_update_preserves_installed_files(upstream_files, monkeypatch, tmp_path, failure):
    output = tmp_path / 'data'
    output.mkdir()
    marker = output / 'manifest.json'
    marker.write_text('old manifest', encoding='utf-8')
    for path in upstream_files:
        target = output / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b'old data')
    before = {p.relative_to(output): p.read_bytes() for p in output.rglob('*') if p.is_file()}

    def validate(stage):
        if failure == 'validation':
            raise ValueError('mechanics changed')
        pytest.fail('Invalid download must not reach validation')

    if failure == 'invalid_json':
        upstream_files['ChineseSimplified/weapons/futuresword.json'] = b'broken JSON'
    elif failure == 'network':
        def unavailable(*args, **kwargs):
            raise URLError('unavailable')
        monkeypatch.setattr(updater.urllib.request, 'urlopen', unavailable)
    monkeypatch.setattr(updater, 'validate_data', validate)
    monkeypatch.setattr(updater.sys, 'argv', ['update_game_data.py', '--skip-enka',
                        '--genshindb-ref', 'ab' * 20, '--output', str(output)])
    with pytest.raises(SystemExit) as exc:
        updater.main()
    assert exc.value.code == 2
    assert {p.relative_to(output): p.read_bytes() for p in output.rglob('*') if p.is_file()} == before
    assert list(tmp_path.iterdir()) == [output]


def test_downloaded_data_passes_real_validators(tmp_path, monkeypatch, upstream_files):
    from pathlib import Path
    from gi_simulator.data.weapons import weapon_paths
    from gi_simulator.data.constellations import constellation_paths
    from gi_simulator.data.artifacts import ARTIFACT_SETS
    from gi_simulator.extensions.registry import characters

    root = Path(__file__).resolve().parents[1] / 'assets/genshindb'
    fixtures = Path(__file__).with_name('fixtures')
    paths = set(weapon_paths()) | set(constellation_paths())
    paths.update(('stats/characters.json', 'stats/talents.json', 'curve/characters.json'))
    paths.update(f'ChineseSimplified/talents/{key}.json' for key in characters())
    paths.update(f'ChineseSimplified/artifacts/{key}.json' for key in ARTIFACT_SETS)
    paths.update(path.relative_to(root).as_posix()
                 for path in (root / 'ChineseSimplified/characters').glob('*.json'))
    upstream_files.clear()
    for path in paths:
        candidates = [fixtures / kind / path for kind in ('weapons', 'constellations')]
        source = next((candidate for candidate in candidates if candidate.is_file()), root / path)
        upstream_files[path] = source.read_bytes()
    monkeypatch.setattr(updater.sys, 'argv', ['update_game_data.py', '--skip-enka',
                        '--genshindb-ref', 'ab' * 20, '--output', str(tmp_path)])
    updater.main()
    manifest = json.loads((tmp_path / 'manifest.json').read_text(encoding='utf-8'))
    assert [source['path'] for source in manifest['sources']] == sorted(paths)
    updater.validate_data(tmp_path)
