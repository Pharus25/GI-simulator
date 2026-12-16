"""Local artifact constants and supported genshin-db set records."""
from copy import deepcopy

from .json_cache import cached_data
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
from gi_simulator.extensions.registry import EquipmentCatalog, equipment_registration, resolve
ARTIFACT_SETS = EquipmentCatalog('artifact', lambda r: r.rules())
SLOT_TYPES = {
    'flower': 'EQUIP_BRACER', 'plume': 'EQUIP_NECKLACE', 'sands': 'EQUIP_SHOES',
    'goblet': 'EQUIP_RING', 'circlet': 'EQUIP_DRESS',
}


def read_artifact_set(key: str, directory=None) -> dict:
    """Validated set record; cached per file version and registration."""
    if key not in ARTIFACT_SETS:
        raise ValueError(f'Unsupported artifact set: {key}; use a registered set or sets={{}}')
    return _read_artifact_set(key, directory)


@cached_data(context=lambda key, directory=None: equipment_registration(f'artifact:{key}'))
def _read_artifact_set(key: str, directory=None) -> dict:
    data = read_json(f'ChineseSimplified/artifacts/{key}.json', directory)
    try:
        if type(data['id']) is not int or data['id'] != equipment_registration(f'artifact:{key}').identity:
            raise ValueError('Unexpected set ID')
        if not isinstance(data['rarityList'], list) or not data['rarityList'] or any(
            type(rarity) is not int or not 1 <= rarity <= 5 for rarity in data['rarityList']
        ):
            raise ValueError('Invalid artifact rarities')
        # 祭礼系列（祭水之人等）只有理之冠一个部位和一件套效果，其余套装五个部位、两件套与四件套效果。
        one_piece = 'effect1Pc' in data
        for field in ('name', *(('effect1Pc',) if one_piece else ('effect2Pc', 'effect4Pc'))):
            if not isinstance(data[field], str) or not data[field].strip():
                raise ValueError(f'Missing {field}')
        validator = resolve(equipment_registration(f'artifact:{key}').passive_validator)
        if validator:
            validator(data)
        for slot, equip_type in SLOT_TYPES.items():
            if one_piece and slot != 'circlet' and slot not in data:
                continue
            if data[slot]['relicType'] != equip_type or not data[slot]['name']:
                raise ValueError(f'Invalid artifact slot: {slot}')
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f'Invalid genshin-db artifact record: {key}: {exc}') from exc
    return data


def validate_artifact_data(directory=None):
    for key in ARTIFACT_SETS:
        read_artifact_set(key, directory)


@cached_data(context=lambda: tuple(equipment_registration(f'artifact:{key}') for key in ARTIFACT_SETS))
def _set_aliases() -> dict[str, str]:
    # Every build validation needs this table; rebuild it only when the registrations change.
    aliases = {}
    for key in ARTIFACT_SETS:
        data = read_artifact_set(key)
        aliases.update({key.casefold(): key, str(data['id']): key, data['name'].casefold(): key})
    return aliases


def normalize_sets(sets, *, max_pieces=5) -> dict[str, int]:
    if not isinstance(sets, dict):
        raise ValueError('sets must map set names/IDs to counts')
    if not sets:
        return {}
    aliases = _set_aliases()
    result = {}
    for name, count in sets.items():
        if type(name) not in (str, int) or type(count) is not int or not 1 <= count <= 5:
            raise ValueError('Set identifiers must be names/IDs and counts must be integers in 1..5')
        key = aliases.get(str(name).casefold())
        if key is None:
            raise ValueError(f'Unsupported artifact set: {name}; override with a registered set or sets={{}}')
        if key in result:
            raise ValueError(f'Duplicate aliases for artifact set: {key}')
        if count > set_slot_count(key):
            raise ValueError(f'Artifact set {key} has only {set_slot_count(key)} piece(s)')
        result[key] = count
    if sum(result.values()) > max_pieces:
        raise ValueError('Set counts exceed equipped artifact count')
    return result


def set_slot_count(key: str) -> int:
    """How many pieces the set has: 1 for the Prayers sets (circlet only), else 5."""
    data = read_artifact_set(key)
    return sum(slot in data for slot in SLOT_TYPES)


def set_descriptions(data: dict) -> dict[str, str]:
    """Set bonus texts by piece count, e.g. ``{'2': ..., '4': ...}`` or ``{'1': ...}`` for the Prayers sets."""
    return {pieces: data[f'effect{pieces}Pc'] for pieces in ('1', '2', '4') if f'effect{pieces}Pc' in data}


def set_effects(key: str, count: int) -> dict:
    data = read_artifact_set(key)
    rules = ARTIFACT_SETS[key]
    return {
        'set': key, 'id': data['id'], 'name': data['name'],
        'automatic': [deepcopy(rule) for rule in rules.get('automatic', ()) if count >= rule['pieces']],
        'manual': [deepcopy(rule) for rule in rules.get('manual', ()) if count >= rule['pieces']],
        'descriptions': set_descriptions(data),
    }
