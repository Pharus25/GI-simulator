"""Shared versioned upstream transport for data update tests."""
import io
from pathlib import Path

import pytest

from scripts import update_game_data as updater
from gi_simulator.data.weapons import weapon_paths
from gi_simulator.data.constellations import constellation_paths
from gi_simulator.data.artifacts import ARTIFACT_SETS
from gi_simulator.extensions.registry import characters


@pytest.fixture
def mock_upstream_downloads(monkeypatch):
    root = Path(__file__).resolve().parents[1] / 'assets/genshindb'
    fixtures = Path(__file__).with_name('fixtures')
    paths = set(weapon_paths()) | set(constellation_paths())
    paths.update(('stats/characters.json', 'stats/talents.json', 'curve/characters.json'))
    paths.update(f'ChineseSimplified/talents/{key}.json' for key in characters())
    paths.update(f'ChineseSimplified/artifacts/{key}.json' for key in ARTIFACT_SETS)
    paths.update(path.relative_to(root).as_posix()
                 for path in (root / 'ChineseSimplified/characters').glob('*.json'))
    prefix = f'https://raw.githubusercontent.com/theBowja/genshin-db/{"ab" * 20}/src/data/'

    def install(overrides=None):
        overrides = overrides or {}
        calls = []

        def github_json(path):
            if path == f'contents/src/data?ref={"ab" * 20}':
                return [dict(name=name, type='dir', sha=name) for name in updater.DATA_DIRECTORIES]
            for directory in updater.DATA_DIRECTORIES:
                if path == f'git/trees/{directory}?recursive=1':
                    return dict(truncated=False, tree=[
                        dict(path=item.removeprefix(f'{directory}/'), type='blob')
                        for item in sorted(paths) if item.startswith(f'{directory}/')])
            pytest.fail(f'Unexpected GitHub request: {path}')

        def fetch(url, **kwargs):
            assert url.startswith(prefix)
            relative = url.removeprefix(prefix)
            calls.append(relative)
            if relative in overrides:
                payload = overrides[relative]
                if isinstance(payload, Exception):
                    raise payload
                return io.BytesIO(payload)
            candidates = [fixtures / kind / relative for kind in ('weapons', 'constellations')]
            source = next((path for path in candidates if path.is_file()), root / relative)
            return io.BytesIO(source.read_bytes())

        monkeypatch.setattr(updater, 'github_json', github_json)
        monkeypatch.setattr(updater.urllib.request, 'urlopen', fetch)
        return calls

    return install
