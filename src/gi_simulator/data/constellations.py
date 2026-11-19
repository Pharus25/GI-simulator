"""Validated native constellation descriptions for implemented characters."""
from .json_cache import cached_by_files
from .paths import genshindb_directory
from .upstream import read_json

from gi_simulator.extensions.registry import characters, resolve
CONSTELLATIONS = {r.key: (r.character_id, r.constellation_id) for r in characters().values() if r.constellation_id is not None}
def constellation_paths():
    return tuple(f'ChineseSimplified/constellations/{r.key}.json' for r in characters().values() if r.constellation_id is not None)


CONSTELLATION_PATHS = constellation_paths()


def _registered_constellations(key=None, *, directory=None):
    return tuple(sorted((r.key, r.character_id, r.constellation_id) for r in characters().values()
                        if r.constellation_id is not None))


def _constellation_files(key, *, directory=None):
    root = directory or genshindb_directory()
    return (root / 'ChineseSimplified' / 'constellations',
            *(root / 'ChineseSimplified' / 'constellations' / f'{name}.json'
              for name, _, _ in _registered_constellations()))


@cached_by_files(_constellation_files, context=_registered_constellations)
def load_constellations(key: str | int, *, directory=None) -> dict:
    registered = {r.key: (r.character_id, r.constellation_id) for r in characters().values() if r.constellation_id is not None}
    normalized = str(key).strip().casefold()
    name = next((name for name, (identity, _) in registered.items() if normalized in (name.casefold(), str(identity))), None)
    if name is None:
        raise KeyError(f'Unsupported constellation data: {key}')
    data = read_json(f'ChineseSimplified/constellations/{name}.json', directory)
    try:
        if type(data['id']) is not int or data['id'] != registered[name][1]:
            raise ValueError('Unexpected constellation record ID')
        if not isinstance(data['name'], str) or not data['name'].strip():
            raise ValueError('Missing character name')
        for index in range(1, 7):
            for field in ('name', 'description', 'descriptionRaw'):
                value = data[f'c{index}'][field]
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f'Missing c{index}.{field}')
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f'Invalid genshin-db constellation record: {key}: {exc}') from exc
    return data


def validate_constellation_data(directory):
    for registration in characters().values():
        if registration.constellation_id is not None:
            load_constellations(registration.key, directory=directory)
