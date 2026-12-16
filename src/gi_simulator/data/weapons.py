"""Validated native genshin-db weapon records and growth calculations."""
import math
import re

from .json_cache import cached_data
from .upstream import read_json


from gi_simulator.extensions.registry import EquipmentCatalog, equipment_registration, resolve

WEAPONS = EquipmentCatalog('weapon', lambda r: r.identity)
WEAPON_IDENTITIES = EquipmentCatalog('weapon', lambda r: (r.metadata.name, r.metadata.weapon_type, r.metadata.main_stat))
WEAPON_RARITIES = EquipmentCatalog('weapon', lambda r: r.metadata.rarity)


def weapon_paths():
    return ('stats/weapons.json', 'curve/weapons.json',
            *(f'ChineseSimplified/weapons/{key}.json' for key in WEAPONS))


WEAPON_PATHS = weapon_paths()


def resolve_weapon(key):
    if type(key) is str and key in WEAPONS:
        # Registered keys are lower-case ASCII and never equal another weapon's ID or Chinese name,
        # so an exact key resolves to itself without scanning the catalog.
        return key
    for name, identity in WEAPONS.items():
        if type(key) in (str, int) and str(key).casefold() in (name.casefold(), WEAPON_IDENTITIES[name][0].casefold(), str(identity)):
            return name
    raise ValueError(f'Unsupported weapon: {key}')


def supports_always_proc(key):
    """Whether the weapon's passive is a chance roll that ``WeaponBuild.always_proc`` can skip."""
    from gi_simulator.extensions.registry import equipment_registration
    return equipment_registration(f'weapon:{key}').always_proc


def max_ascension(rarity):
    """One- and two-star weapons stop at level 70 (ascension 4); the rest reach 90 (ascension 6)."""
    return 4 if rarity <= 2 else 6


def max_refinement(rarity):
    """One- and two-star weapons cannot be refined."""
    return 1 if rarity <= 2 else 5


def max_progression(key):
    """The highest (level, ascension) a registered weapon reaches."""
    ascension = max_ascension(WEAPON_RARITIES[resolve_weapon(key)])
    return (20, 40, 50, 60, 70, 80, 90)[ascension], ascension


def validate_progression(level, ascension, refinement, rarity=5):
    if any(type(value) is not int for value in (level, ascension, refinement)):
        raise ValueError('Weapon level, ascension and refinement must be integers')
    minimum = (1, 20, 40, 50, 60, 70, 80)
    maximum = (20, 40, 50, 60, 70, 80, 90)
    if not 0 <= ascension <= max_ascension(rarity) or not minimum[ascension] <= level <= maximum[ascension]:
        raise ValueError('Invalid weapon level/ascension combination')
    if not 1 <= refinement <= max_refinement(rarity):
        raise ValueError(f'Weapon refinement must be between 1 and {max_refinement(rarity)}')


def _number(value, *, positive=False):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or (positive and value == 0):
        raise ValueError('Expected a finite non-negative weapon attribute')
    return value


def passive_record(meta, refinement):
    """The upstream passive record of one refinement rank.

    A few weapons (Sword of Descension) only have ``r1`` upstream because refining them changes nothing, so every
    rank reads ``r1``. A record that has some but not all of r2～r5 is still an error.
    """
    if not any(f'r{rank}' in meta for rank in range(2, 6)):
        return meta['r1']
    return meta[f'r{refinement}']


def read_weapon_data(key, directory=None):
    key = resolve_weapon(key)
    meta = read_json(f'ChineseSimplified/weapons/{key}.json', directory)
    records = read_json('stats/weapons.json', directory)
    curves = read_json('curve/weapons.json', directory)
    try:
        record = records[key]
        name, weapon_type, stat_type = WEAPON_IDENTITIES[key]
        rarity = WEAPON_RARITIES[key]
        if (type(meta['id']) is not int or meta['id'] != WEAPONS[key]
                or meta['name'] != name or meta['weaponType'] != weapon_type
                or type(meta['rarity']) is not int or meta['rarity'] != rarity):
            raise ValueError('Unexpected weapon identity or stat type')
        if stat_type is None:
            # One- and two-star weapons have neither a secondary stat nor a passive upstream.
            if (rarity > 2 or any(field in meta for field in ('mainStatType', 'effectName', 'r1'))
                    or 'specialized' in record or record['base']['specialized'] != 0):
                raise ValueError('Unexpected weapon identity or stat type')
        elif (meta['mainStatType'] != stat_type or record['specialized'] != meta['mainStatType']
                or not isinstance(meta['effectName'], str) or not meta['effectName']):
            raise ValueError('Unexpected weapon identity or stat type')
        base = record['base']
        top = (20, 40, 50, 60, 70, 80, 90)[max_ascension(rarity)]
        for stat in ('attack', 'specialized'):
            # The broken Prized Isshin Blade has no secondary stat: its base value is 0.
            _number(base[stat], positive=stat == 'attack')
            for level in range(1, top + 1):
                _number(curves[str(level)][record['curve'][stat]], positive=True)
        if _number(meta['baseAtkValue'], positive=True) != base['attack']:
            raise ValueError('Inconsistent weapon base attack')
        promotion = record['promotion']
        stages = [20, 40, 50, 60, 70, 80, 90][:max_ascension(rarity) + 1]
        if (len(promotion) != len(stages) or any(type(p['maxlevel']) is not int for p in promotion)
                or [p['maxlevel'] for p in promotion] != stages):
            raise ValueError('Unexpected weapon promotion stages')
        for p in promotion:
            _number(p['attack'])
        validator = resolve(equipment_registration(f'weapon:{key}').passive_validator)
        ranks = [validator(passive_record(meta, rank), rank) if validator else []
                 for rank in range(1, max_refinement(rarity) + 1)]
    except (KeyError, TypeError, ValueError, IndexError, OverflowError) as exc:
        raise ValueError(f'Invalid genshin-db weapon record: {key}: {exc}') from exc
    return meta, record, curves, ranks


def weapon_properties(key, level, ascension, refinement, directory=None):
    """Metadata, base attack, main stat and passive values; cached and read-only."""
    validate_progression(level, ascension, refinement, WEAPON_RARITIES[resolve_weapon(key)])
    return _weapon_properties(resolve_weapon(key), level, ascension, refinement, directory)


@cached_data(context=lambda key, *_, **__: equipment_registration(f'weapon:{key}'))
def _weapon_properties(key, level, ascension, refinement, directory=None):
    meta, record, curves, ranks = read_weapon_data(key, directory)
    growth = curves[str(level)]
    attack = record['base']['attack'] * growth[record['curve']['attack']] + record['promotion'][ascension]['attack']
    specialized = record['base']['specialized'] * growth[record['curve']['specialized']]
    _number(attack, positive=True)
    _number(specialized)
    return meta, attack, specialized, ranks[refinement - 1]


def validate_weapon_data(directory):
    for key in WEAPONS:
        read_weapon_data(key, directory)
        top = max_ascension(WEAPON_RARITIES[key]) + 1
        for ascension, (minimum, maximum) in enumerate(zip((1, 20, 40, 50, 60, 70, 80)[:top], (20, 40, 50, 60, 70, 80, 90)[:top])):
            for level in (minimum, maximum):
                weapon_properties(key, level, ascension, 1, directory)
