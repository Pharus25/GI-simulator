"""Local artifact constants and supported genshin-db set records."""
from copy import deepcopy

from .upstream import read_json

# 固定属性按数值，百分比按百分数保存。
SUBSTAT_AVERAGES = {
    'flat_hp': 253.94, 'flat_attack': 16.535, 'flat_defense': 19.675,
    'hp_percent': 4.955, 'attack_percent': 4.955, 'defense_percent': 6.195,
    'crit_rate': 3.305, 'crit_damage': 6.605, 'elemental_mastery': 19.815,
    'energy_recharge': 5.505,
}
FIVE_STAR_MAIN_STATS = {
    'flat_hp': 4780, 'flat_attack': 311,
    'hp_percent': 46.6, 'attack_percent': 46.6, 'defense_percent': 58.3,
    'elemental_mastery': 186.5, 'energy_recharge': 51.8,
    'crit_rate': 31.1, 'crit_damage': 62.2, 'healing_bonus': 35.9,
    'physical_damage_bonus': 58.3,
    **{f'{element}_damage_bonus': 46.6 for element in
       ('pyro', 'hydro', 'anemo', 'electro', 'dendro', 'cryo', 'geo')},
}

# Add a genshin-db record and its explicit calculation rules to support another set.
ARTIFACT_SETS = {
    'goldentroupe': {
        'id': 15032,
        'automatic': (
            {'pieces': 2, 'stats': {'damage_bonus': 20}, 'damage_types': ['skill']},
            {'pieces': 4, 'stats': {'damage_bonus': 25}, 'damage_types': ['skill']},
        ),
        'manual': ({'pieces': 4, 'stats': {'damage_bonus': 25}, 'damage_types': ['skill'],
                    'condition': '后台由 off_field 自动判断；登场两秒内由 EquipmentState.golden_troupe.recent_switch 显式表示。'},),
    },
    'finaleofthedeepgalleries': {
        'id': 15040,
        'automatic': ({'pieces': 2, 'stats': {'elemental_damage_bonus': {'cryo': 15}}, 'damage_types': []},),
        'manual': ({'pieces': 4, 'stats': {'damage_bonus': 60}, 'damage_types': ['normal', 'burst'],
                    'condition': '通过 EquipmentState 指定当前能量及两类增伤的六秒禁用状态。'},),
    },

}
SLOT_TYPES = {
    'flower': 'EQUIP_BRACER', 'plume': 'EQUIP_NECKLACE', 'sands': 'EQUIP_SHOES',
    'goblet': 'EQUIP_RING', 'circlet': 'EQUIP_DRESS',
}


def read_artifact_set(key: str, directory=None) -> dict:
    if key not in ARTIFACT_SETS:
        raise ValueError(f'Unsupported artifact set: {key}; use a registered set or sets={{}}')
    data = read_json(f'ChineseSimplified/artifacts/{key}.json', directory)
    try:
        if type(data['id']) is not int or data['id'] != ARTIFACT_SETS[key]['id']:
            raise ValueError('Unexpected set ID')
        if not isinstance(data['rarityList'], list) or not data['rarityList'] or any(
            type(rarity) is not int or not 1 <= rarity <= 5 for rarity in data['rarityList']
        ):
            raise ValueError('Invalid artifact rarities')
        for field in ('name', 'effect2Pc', 'effect4Pc'):
            if not isinstance(data[field], str) or not data[field].strip():
                raise ValueError(f'Missing {field}')
        if key == 'finaleofthedeepgalleries' and (
            data['effect2Pc'] != '获得15%冰元素伤害加成。' or
            data['effect4Pc'] != '装备者的元素能量为0时，普通攻击造成的伤害提升60%，元素爆发造成的伤害提升60%。装备者的普通攻击造成伤害后，上述元素爆发伤害提升效果将失效6秒；装备者的元素爆发造成伤害后，上述普通攻击伤害提升效果将失效6秒。角色处于队伍后台也能触发。'
        ):
            raise ValueError('Artifact description changed; review calculation rules')
        for slot, equip_type in SLOT_TYPES.items():
            if data[slot]['relicType'] != equip_type or not data[slot]['name']:
                raise ValueError(f'Invalid artifact slot: {slot}')
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f'Invalid genshin-db artifact record: {key}: {exc}') from exc
    return data


def validate_artifact_data(directory=None):
    for key in ARTIFACT_SETS:
        read_artifact_set(key, directory)


def normalize_sets(sets, *, max_pieces=5) -> dict[str, int]:
    if not isinstance(sets, dict):
        raise ValueError('sets must map set names/IDs to counts')
    if not sets:
        return {}
    aliases = {}
    for key in ARTIFACT_SETS:
        data = read_artifact_set(key)
        aliases.update({key.casefold(): key, str(data['id']): key, data['name'].casefold(): key})
    result = {}
    for name, count in sets.items():
        if type(name) not in (str, int) or type(count) is not int or not 1 <= count <= 5:
            raise ValueError('Set identifiers must be names/IDs and counts must be integers in 1..5')
        key = aliases.get(str(name).casefold())
        if key is None:
            raise ValueError(f'Unsupported artifact set: {name}; override with a registered set or sets={{}}')
        if key in result:
            raise ValueError(f'Duplicate aliases for artifact set: {key}')
        result[key] = count
    if sum(result.values()) > max_pieces:
        raise ValueError('Set counts exceed equipped artifact count')
    return result


def set_effects(key: str, count: int) -> dict:
    data = read_artifact_set(key)
    rules = ARTIFACT_SETS[key]
    return {
        'set': key, 'id': data['id'], 'name': data['name'],
        'automatic': [deepcopy(rule) for rule in rules['automatic'] if count >= rule['pieces']],
        'manual': [deepcopy(rule) for rule in rules['manual'] if count >= rule['pieces']],
        'descriptions': {'2': data['effect2Pc'], '4': data['effect4Pc']},
    }
