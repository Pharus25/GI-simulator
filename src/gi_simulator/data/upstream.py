"""Read native genshin-db files and adapt attributes to Enka property IDs."""
import json
import math
from importlib.resources import files
from enka.enums.gi import FightPropType
from gi_simulator.data.paths import genshindb_directory
from .json_cache import read_cached_json


ELEMENTS = {'NONE': 'None', 'PYRO': 'Fire', 'HYDRO': 'Water', 'ANEMO': 'Wind',
            'CRYO': 'Ice', 'GEO': 'Rock', 'ELECTRO': 'Electric', 'DENDRO': 'Grass'}


def read_json(path, directory=None, *, keys=None):
    """Read JSON, optionally sharing snapshots for repeated subtree queries.

    Keys select a cached subtree before copying it. Full-file consumers retain fresh
    reads, avoiding the overhead of copying large character/stat snapshots.
    """
    root = directory or genshindb_directory()
    try:
        source = root.joinpath(*path.split('/'))
        if keys is None:
            return json.loads(source.read_text(encoding='utf-8'))
        return read_cached_json(source, keys=keys)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f'Missing asset {root / path}; run python scripts/update_game_data.py --skip-enka'
        ) from exc


def read_skill_parameters(character_key, directory=None):
    """Read each character's declared aliases and grouping without role-specific branches."""
    from gi_simulator.extensions.registry import character_registration
    registration = character_registration(character_key)
    definition = registration.definition()
    if definition is None:
        raise ValueError(f'Character {registration.key} has no skill definition')
    values = read_json('stats/talents.json', directory, keys=(definition.key,))
    return definition.export_parameters(values)


def read_character_metadata(character_id, *, name=None):
    """Read compatibility metadata without loading stats or growth curves."""
    root = genshindb_directory()
    if not root.is_dir():
        raise FileNotFoundError(
            f'Missing asset {root}; run python scripts/update_game_data.py --skip-enka')
    index = root / 'index/ChineseSimplified/characters.json'
    if name is not None and index.is_file():
        names = read_cached_json(index, keys=('names',))
        key = names.get(name)
        if key is not None:
            record = read_json(f'ChineseSimplified/characters/{key}.json', keys=())
            if record['id'] == character_id:
                return record
    # Support older assets and characters whose display names were changed.
    for path in (root / 'ChineseSimplified/characters').glob('*.json'):
        if read_cached_json(path, keys=('id',)) == character_id:
            return read_cached_json(path)
    return None


def read_character_data(directory=None):
    """Read only character attributes, metadata and growth curves."""
    def read(path):
        return read_json(path, directory)
    stats = read('stats/characters.json')
    characters = {}
    for name, values in stats.items():
        meta = read(f'ChineseSimplified/characters/{name}.json')
        key = str(meta['id'])
        if key in characters:
            raise ValueError(f'Duplicate character ID: {key}')
        characters[key] = dict(id=meta['id'], name=meta['name'], key=name, weapon_type=meta['weaponType'],
            element=ELEMENTS[meta['elementType'].removeprefix('ELEMENT_')], **values)
    return dict(characters=characters, curves=read('curve/characters.json'))


def validate_skill_arrays(parameters):
    """Reject changed/partial upstream array formats before updating data."""
    def check(values):
        if not isinstance(values, list) or not values:
            raise ValueError('Expected a non-empty skill array')
        if isinstance(values[0], list):
            for value in values:
                check(value)
        elif len(values) != 15 or not all(
            type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in values
        ):
            raise ValueError('Expected 15 finite non-negative talent level values')
    for values in parameters.values():
        check(values)


def character_properties(snapshot, key, level, ascension):
    """Return Enka ratio-valued properties for a naked character."""
    if type(level) is not int or type(ascension) is not int:
        raise ValueError('level and ascension must be integers')
    minimum = (1, 20, 40, 50, 60, 70, 80)
    maximum = (20, 40, 50, 60, 70, 80, 100)
    if not 0 <= ascension <= 6 or not minimum[ascension] <= level <= maximum[ascension]:
        raise ValueError('Invalid level/ascension combination')
    record = snapshot['characters'][str(key)]
    base, promotion = record['base'], record['promotion'][ascension]
    props = {'20': base['critrate'], '22': base['critdmg'], '23': 1.0}
    corrections = json.loads(files('gi_simulator').joinpath('data', 'character_corrections.json').read_text(encoding='utf-8'))
    for name, value in corrections.get(str(key), {}).get('stats', {}).items():
        # Only fill attributes absent from genshin-db's base record.
        if name == 'FIGHT_PROP_ELEMENT_MASTERY':
            value = base.get('elementalmastery', value)
        props[str(FightPropType[name].value)] = value
    for stat, prop in (('hp', '1'), ('attack', '4'), ('defense', '7')):
        growth = snapshot['curves'][str(level)][record['curve'][stat]]
        props[prop] = base[stat] * growth + promotion[stat]
        if not math.isfinite(props[prop]) or props[prop] <= 0:
            raise ValueError(f'Invalid {stat} for {key}')
    specialized = str(FightPropType[record['specialized']].value)
    props[specialized] = props.get(specialized, 0) + promotion['specialized']
    if not all(math.isfinite(value) for value in props.values()):
        raise ValueError(f'Non-finite attributes for {key}')
    return record, props
