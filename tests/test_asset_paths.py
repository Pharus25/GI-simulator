"""Resource discovery works after moving path helpers into the data package."""
from pathlib import Path

from gi_simulator.data import paths


def test_checkout_assets_do_not_depend_on_working_directory(monkeypatch, tmp_path):
    monkeypatch.delenv('GI_SIMULATOR_ASSETS', raising=False)
    monkeypatch.chdir(tmp_path)
    checkout = Path(__file__).resolve().parents[1]
    assert paths.assets_directory() == checkout / 'assets'
    assert paths.genshindb_directory() == checkout / 'assets/genshindb'


def test_custom_assets_override_checkout(monkeypatch, tmp_path):
    destination = tmp_path / 'custom-assets'
    monkeypatch.setenv('GI_SIMULATOR_ASSETS', str(destination))
    assert paths.assets_directory() == destination
    assert paths.genshindb_directory() == destination / 'genshindb'


def test_installed_package_defaults_to_working_directory(monkeypatch, tmp_path):
    monkeypatch.delenv('GI_SIMULATOR_ASSETS', raising=False)
    monkeypatch.setattr(paths, '__file__', str(
        tmp_path / 'installation/Lib/site-packages/gi_simulator/data/paths.py'))
    working = tmp_path / 'working'
    working.mkdir()
    monkeypatch.chdir(working)
    assert paths.assets_directory() == working / 'assets'
