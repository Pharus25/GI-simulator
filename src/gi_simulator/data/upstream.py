"""Read native genshin-db files and adapt attributes to Enka property IDs."""
import json
import math
from pathlib import Path
from importlib.resources import files
from enka.enums.gi import FightPropType
from gi_simulator.catalog.travelers import FORM_IDS, FORMS, LUMINE, PROTAGONIST_IDS, STORY_STATS, TRAVELERS
from gi_simulator.data.paths import genshindb_directory
from .json_cache import cached_data, read_cached_json


ELEMENTS = {'NONE': 'None', 'PYRO': 'Fire', 'HYDRO': 'Water', 'ANEMO': 'Wind',
            'CRYO': 'Ice', 'GEO': 'Rock', 'ELECTRO': 'Electric', 'DENDRO': 'Grass'}


def read_json(path, directory=None, *, keys=None):
    """Read JSON; with ``keys`` return a shared, read-only cached subtree.

    Without keys the file is parsed again into a fresh mutable object; that path is meant
    for validation and update scripts, while repeated lookups should pass ``keys``.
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
    """Read each character's semantic parameter declarations."""
    from gi_simulator.extensions.registry import character_registration
    registration = character_registration(character_key)
    definition = registration.definition()
    if definition is None:
        raise ValueError(f'Character {registration.key} has no skill definition')
    values = read_json('stats/talents.json', directory, keys=(definition.key,))
    return definition.export_parameters(values)


@cached_data(maxsize=512)
def character_record_path(character_id, *, name=None):
    """Path of the character record with this ID, preferring the display-name index."""
    if character_id in FORM_IDS:  # 旅行者的元素形态没有自己的角色记录。
        character_id, name = PROTAGONIST_IDS[LUMINE], None
    root = genshindb_directory()
    if not root.is_dir():
        raise FileNotFoundError(
            f'Missing asset {root}; run python scripts/update_game_data.py --skip-enka')
    index = root / 'index/ChineseSimplified/characters.json'
    if name is not None and index.is_file():
        key = read_cached_json(index, keys=('names',)).get(name)
        if key is not None:
            if read_json(f'ChineseSimplified/characters/{key}.json', keys=('id',)) == character_id:
                return str(root / 'ChineseSimplified' / 'characters' / f'{key}.json')
    # Resolve by stable ID when no display name is supplied or the name has changed.
    for path in (root / 'ChineseSimplified/characters').glob('*.json'):
        if read_cached_json(path, keys=('id',)) == character_id:
            return str(path)
    return None


def read_character_metadata(character_id, *, name=None):
    """Read weapon/artifact eligibility metadata without loading stats or growth curves."""
    path = character_record_path(character_id, name=name)
    return None if path is None else read_cached_json(Path(path))


def read_character_weapon_type(character_id, *, name=None):
    """Weapon type of a character record, without copying the whole record."""
    path = character_record_path(character_id, name=name)
    return None if path is None else read_cached_json(Path(path), keys=('weaponType',))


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
    traveler = characters.get(str(PROTAGONIST_IDS[LUMINE]))
    if traveler is not None:
        for form in TRAVELERS:
            element, label = FORMS[form.key]
            characters[str(form.character_id)] = {**traveler, 'id': form.character_id, 'key': form.key,
                'name': f'旅行者（{label}）', 'element': ELEMENTS[element.upper()], 'permanent': dict(STORY_STATS)}
    return dict(characters=characters, curves=read('curve/characters.json'))


def validate_skill_arrays(parameters):
    """Reject changed/partial upstream array formats before updating data."""
    def check(values):
        if not isinstance(values, list) or not values:
            raise ValueError('Expected a non-empty skill array')
        if len(values) != 15 or not all(
            type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in values
        ):
            raise ValueError('Expected 15 finite non-negative talent level values')
    for values in parameters.values():
        check(values)


def validate_character_names(character_key, directory=None, *, talents=None,
                             constellations=None, terms=None):
    """Check display names used by an implementation against upstream records.

    ``talents`` / ``constellations`` map a record part (``combat2``, ``c1``...)
    to its expected name. ``terms`` maps a term used in logs or buffs to the
    ``(kind, part)`` whose description must mention it.
    """
    records = {kind: read_json(f'ChineseSimplified/{kind}/{character_key}.json', directory)
               for kind in ('talents', 'constellations')}
    for kind, names in (('talents', talents or {}), ('constellations', constellations or {})):
        for part, expected in names.items():
            actual = records[kind][part]['name']
            if actual != expected:
                raise ValueError(f'{character_key} {part} name changed upstream: {actual!r} '
                                 f'(definition.py expects {expected!r})')
    for term, (kind, part) in (terms or {}).items():
        if term not in records[kind][part]['description']:
            raise ValueError(f'{character_key} {part} description no longer mentions {term!r}; '
                             'review definition.py names')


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
    for name, value in record.get('permanent', {}).items():  # 剧情等永久加成，不随等级变化。
        prop = str(FightPropType[name].value)
        props[prop] = props.get(prop, 0) + value
    if not all(math.isfinite(value) for value in props.values()):
        raise ValueError(f'Non-finite attributes for {key}')
    return record, props
