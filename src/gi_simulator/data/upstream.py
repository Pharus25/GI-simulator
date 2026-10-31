"""Read native genshin-db files and adapt attributes to Enka property IDs."""
import json
import math
from importlib.resources import files
from enka.enums.gi import FightPropType
from gi_simulator.data.paths import genshindb_directory


ELEMENTS = {'NONE': 'None', 'PYRO': 'Fire', 'HYDRO': 'Water', 'ANEMO': 'Wind',
            'CRYO': 'Ice', 'GEO': 'Rock', 'ELECTRO': 'Electric', 'DENDRO': 'Grass'}


def skill_parameters(talents):
    """Keep semantic parameter names for callers, without Go parsing."""
    a, e, q = (talents[key] for key in ('combat1', 'combat2', 'combat3'))
    return dict(attack=[[a['param1']], [a['param2']], [a['param3'], a['param4']]],
                charge=a['param5'], collision=a['param7'], lowPlunge=a['param8'],
                highPlunge=a['param9'], skillInital=e['param1'], skillDot=e['param2'],
                arkhe=e['param4'], burst=q['param1'], burstHealPer=q['param2'],
                burstHealFlat=q['param3'])


def read_json(path, directory=None):
    """Read one upstream file, including from an unpacked validation directory."""
    root = directory or genshindb_directory()
    try:
        return json.loads(root.joinpath(*path.split('/')).read_text(encoding='utf-8'))
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f'Missing asset {root / path}; run python scripts/update_game_data.py --skip-enka'
        ) from exc


def read_skill_parameters(character_key, directory=None):
    """Return the supported semantic aliases without loading character records."""
    if character_key == 'vodyanitsa':
        from gi_simulator.skills.vodyanitsa import DEFINITION
        values = read_json('stats/talents.json', directory)['vodyanitsa']
        result = {key: values[component.combat][component.parameter] for key, component in DEFINITION.components.items() if component.fixed_multiplier is None}
        result.update(heal_flat=values['combat2']['param5'], heal_percent=values['combat2']['param6'])
        return result
    if character_key == 'furina':
        from gi_simulator.skills.furina import DEFINITION
        values = read_json('stats/talents.json', directory)['furina']
        return {key: values[component.combat][component.parameter] for key, component in DEFINITION.components.items() if component.fixed_multiplier is None}
    if character_key == 'skirk':
        from gi_simulator.skills.skirk import DEFINITION
        values = read_json('stats/talents.json', directory)['skirk']
        result = {key: values[component.combat][component.parameter] for key, component in DEFINITION.components.items() if component.fixed_multiplier is None}
        result.update({f'burst_{key}': values['combat3'][key] for key in ('param3', 'param4', 'param5', 'param6', 'param7')})
        return result
    if character_key != 'escoffier':
        from gi_simulator.extensions.registry import character_registration
        definition = character_registration(character_key).definition()
        values = read_json('stats/talents.json', directory)[character_key]
        return {key: values[c.combat][c.parameter] for key, c in definition.components.items() if c.fixed_multiplier is None}
    return skill_parameters(read_json('stats/talents.json', directory)[character_key])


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
