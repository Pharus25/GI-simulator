"""Validated native constellation descriptions for implemented characters."""
from .upstream import read_json

CONSTELLATION_PATHS = ('ChineseSimplified/constellations/escoffier.json',)


def load_constellations(key: str | int, *, directory=None) -> dict:
    if str(key) not in ('escoffier', '10000112'):
        raise KeyError(f'Unsupported constellation data: {key}')
    data = read_json(CONSTELLATION_PATHS[0], directory)
    try:
        if type(data['id']) is not int or data['id'] != 11201:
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
    load_constellations('escoffier', directory=directory)
