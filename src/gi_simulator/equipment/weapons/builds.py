"""Weapon construction, base attributes, and summaries."""
from gi_simulator.data.weapons import weapon_properties
from gi_simulator.models.weapons import WeaponBuild, validate_weapon_target


WEAPON_STAT_FIELDS = {
    'FIGHT_PROP_CRITICAL': 'crit_rate',
    'FIGHT_PROP_CRITICAL_HURT': 'crit_damage',
    'FIGHT_PROP_CHARGE_EFFICIENCY': 'energy_recharge',
    'FIGHT_PROP_HP_PERCENT': 'hp_percent',
    'FIGHT_PROP_ATTACK_PERCENT': 'attack_percent',
    'FIGHT_PROP_DEFENSE_PERCENT': 'defense_percent',
    'FIGHT_PROP_ELEMENT_MASTERY': 'elemental_mastery',
    'FIGHT_PROP_PHYSICAL_ADD_HURT': 'physical_damage_bonus',
}


def load_weapon(key: str | int, *, level: int = 90, ascension: int = 6, refinement: int = 1) -> WeaponBuild:
    build = WeaponBuild(key=key, level=level, ascension=ascension, refinement=refinement)
    resolve_weapon_properties(build)
    return build


def resolve_weapon_properties(build: WeaponBuild):
    """Validate a build and resolve its metadata, base stats and passive values."""
    checked = WeaponBuild.model_validate(build.model_dump())
    return weapon_properties(checked.key, checked.level, checked.ascension, checked.refinement)


def weapon_stats(character, build):
    """Base weapon attributes, keyed by their actual stat type."""
    if build is None:
        return {}
    validate_weapon_target(character, build)
    meta, attack, specialized, _ = resolve_weapon_properties(build)
    field = WEAPON_STAT_FIELDS[meta['mainStatType']]
    return {'base_attack': attack, field: specialized}


def weapon_summary(build):
    meta, attack, specialized, ranks = resolve_weapon_properties(build)
    from gi_simulator.extensions.registry import equipment_registration, resolve
    registration = equipment_registration(f'weapon:{build.key}')
    field = WEAPON_STAT_FIELDS[meta['mainStatType']]
    builder = resolve(registration.summary_builder)
    return {**build.model_dump(), 'id': meta['id'], 'name': meta['name'], 'rarity': meta['rarity'],
            'weapon_type': meta['weaponType'], 'base_attack': attack,
            field: specialized if field == 'elemental_mastery' else specialized * 100,
            'units': '百分比以百分数表示，其余为固定值',
            'passive': {'name': meta['effectName'], 'description': meta[f'r{build.refinement}']['description'],
                        **(builder(ranks) if builder else {})}}
