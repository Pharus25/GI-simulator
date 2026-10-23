import io
import json
from urllib.error import URLError

import pytest

from scripts import update_game_data as updater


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
