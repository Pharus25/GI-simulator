"""Validated native genshin-db weapon records and growth calculations."""
import math
import re

from .upstream import read_json


WEAPONS = {'symphonistofscents': 13514, 'azurelight': 11517, 'splendoroftranquilwaters': 11513,
           'favoniussword': 11401, 'thrillingtalesofdragonslayers': 14302}
WEAPON_IDENTITIES = {
    'splendoroftranquilwaters': ('静水流涌之辉', 'WEAPON_SWORD_ONE_HAND', 'FIGHT_PROP_CRITICAL_HURT'),
    'symphonistofscents': ('香韵奏者', 'WEAPON_POLE', 'FIGHT_PROP_CRITICAL_HURT'),
    'azurelight': ('苍耀', 'WEAPON_SWORD_ONE_HAND', 'FIGHT_PROP_CRITICAL'),
    'favoniussword': ('西风剑', 'WEAPON_SWORD_ONE_HAND', 'FIGHT_PROP_CHARGE_EFFICIENCY'),
    'thrillingtalesofdragonslayers': ('讨龙英杰谭', 'WEAPON_CATALYST', 'FIGHT_PROP_HP_PERCENT'),
}
WEAPON_RARITIES = {key: (4 if key == 'favoniussword' else
                        3 if key == 'thrillingtalesofdragonslayers' else 5) for key in WEAPONS}
WEAPON_PATHS = ('stats/weapons.json', 'curve/weapons.json',
                *(f'ChineseSimplified/weapons/{key}.json' for key in WEAPONS))
HEALING_BUFF_DURATION = 3


def resolve_weapon(key):
    for name, identity in WEAPONS.items():
        if type(key) in (str, int) and str(key).casefold() in (name, WEAPON_IDENTITIES[name][0], str(identity)):
            return name
    raise ValueError(f'Unsupported weapon: {key}')


def validate_progression(level, ascension, refinement):
    if any(type(value) is not int for value in (level, ascension, refinement)):
        raise ValueError('Weapon level, ascension and refinement must be integers')
    minimum = (1, 20, 40, 50, 60, 70, 80)
    maximum = (20, 40, 50, 60, 70, 80, 90)
    if not 0 <= ascension <= 6 or not minimum[ascension] <= level <= maximum[ascension]:
        raise ValueError('Invalid weapon level/ascension combination')
    if not 1 <= refinement <= 5:
        raise ValueError('Weapon refinement must be between 1 and 5')


def _number(value, *, positive=False):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or (positive and value == 0):
        raise ValueError('Expected a finite non-negative weapon attribute')
    return value


def read_weapon_data(key, directory=None):
    key = resolve_weapon(key)
    meta = read_json(f'ChineseSimplified/weapons/{key}.json', directory)
    records = read_json('stats/weapons.json', directory)
    curves = read_json('curve/weapons.json', directory)
    try:
        record = records[key]
        name, weapon_type, stat_type = WEAPON_IDENTITIES[key]
        if (type(meta['id']) is not int or meta['id'] != WEAPONS[key]
                or meta['name'] != name or meta['weaponType'] != weapon_type
                or type(meta['rarity']) is not int or meta['rarity'] != WEAPON_RARITIES[key]
                or meta['mainStatType'] != stat_type
                or record['specialized'] != meta['mainStatType']
                or not isinstance(meta['effectName'], str) or not meta['effectName']):
            raise ValueError('Unexpected weapon identity or stat type')
        base = record['base']
        for stat in ('attack', 'specialized'):
            _number(base[stat], positive=True)
            for level in range(1, 91):
                _number(curves[str(level)][record['curve'][stat]], positive=True)
        if _number(meta['baseAtkValue'], positive=True) != base['attack']:
            raise ValueError('Inconsistent weapon base attack')
        promotion = record['promotion']
        if (len(promotion) != 7 or any(type(p['maxlevel']) is not int for p in promotion)
                or [p['maxlevel'] for p in promotion] != [20, 40, 50, 60, 70, 80, 90]):
            raise ValueError('Unexpected weapon promotion stages')
        for p in promotion:
            _number(p['attack'])
        ranks = []
        for rank in range(1, 6):
            entry = meta[f'r{rank}']
            values = entry['values']
            if key in ('favoniussword', 'thrillingtalesofdragonslayers'):
                expected_values = ([f'{50 + rank * 10}%', str(13.5 - rank * 1.5).removesuffix('.0')]
                                   if key == 'favoniussword' else [f'{18 + rank * 6}%'])
                if values != expected_values:
                    raise ValueError('Weapon refinement parameters changed')
                expected = (f'攻击造成暴击时，有{values[0]}的几率产生少量元素微粒，能为角色恢复6点元素能量。该效果每{values[1]}秒只能触发一次。'
                            if key == 'favoniussword' else
                            f'主动切换角色时，新登场的角色攻击力提升{values[0]}，持续10秒。该效果每20秒只能触发一次。')
                if entry['description'] != expected:
                    raise ValueError('Weapon passive description changed; review calculation rules')
                ranks.append([float(value.rstrip('%')) for value in values])
                continue
            if not isinstance(values, list) or len(values) != (2 if key == 'splendoroftranquilwaters' else 3) or any(
                not isinstance(v, str) or not re.fullmatch(r'\d+(?:\.\d+)?%', v) for v in values
            ):
                raise ValueError('Expected three refinement percentages')
            parsed = [_number(float(v[:-1])) for v in values]
            if key == 'splendoroftranquilwaters':
                expected = (f'装备者的当前生命值提升或降低时，元素战技造成的伤害提升{values[0]}，该效果持续6秒，至多叠加3次，每0.2秒至多触发一次；队伍中其他角色的当前生命值提升或降低时，装备者的生命值上限提升{values[1]}，该效果持续6秒，至多叠加2次，每0.2秒至多触发一次。装备者处于队伍后台时，依然能触发上述效果。')
                if entry['description'] != expected:
                    raise ValueError('Weapon passive description changed')
                ranks.append(parsed)
                continue
            expected = (f'攻击力提升{values[0]}；当装备此武器的角色处于队伍后台时，攻击力额外提升{values[1]}。'
                        f'进行治疗后，装备者与受到治疗的角色会获得「甘美回奏」的效果，攻击力提升{values[2]}，'
                        f'持续{HEALING_BUFF_DURATION}秒。装备者处于队伍后台时，依然能触发上述效果。')
            if key == 'azurelight':
                expected = (f'施放元素战技后的12秒内，攻击力提升{values[0]}。持续期间，装备者的元素能量为0时，'
                            f'攻击力还会提升{values[1]}，且暴击伤害提升{values[2]}。')
            if entry['description'] != expected:
                raise ValueError('Weapon passive description changed; review calculation rules')
            ranks.append(parsed)
    except (KeyError, TypeError, ValueError, IndexError, OverflowError) as exc:
        raise ValueError(f'Invalid genshin-db weapon record: {key}: {exc}') from exc
    return meta, record, curves, ranks


def weapon_properties(key, level, ascension, refinement, directory=None):
    validate_progression(level, ascension, refinement)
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
        for ascension, (minimum, maximum) in enumerate(zip((1, 20, 40, 50, 60, 70, 80), (20, 40, 50, 60, 70, 80, 90))):
            for level in (minimum, maximum):
                weapon_properties(key, level, ascension, 1, directory)
