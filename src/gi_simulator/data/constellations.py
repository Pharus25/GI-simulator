"""Validated native constellation descriptions for implemented characters."""
from .upstream import read_json

CONSTELLATIONS = {'escoffier': (10000112, 11201), 'skirk': (10000114, 11401), 'furina': (10000089, 8901),
                 'vodyanitsa': (10000140, 14001)}
CONSTELLATION_PATHS = tuple(f'ChineseSimplified/constellations/{key}.json' for key in CONSTELLATIONS)


def load_constellations(key: str | int, *, directory=None) -> dict:
    name = next((name for name, (identity, _) in CONSTELLATIONS.items() if str(key) in (name, str(identity))), None)
    if name is None:
        raise KeyError(f'Unsupported constellation data: {key}')
    data = read_json(f'ChineseSimplified/constellations/{name}.json', directory)
    try:
        if type(data['id']) is not int or data['id'] != CONSTELLATIONS[name][1]:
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
    for key in CONSTELLATIONS:
        load_constellations(key, directory=directory)
