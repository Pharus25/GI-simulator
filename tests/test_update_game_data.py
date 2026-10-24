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
