"""Weapon construction, base attributes, and summaries."""
from gi_simulator.data.weapons import passive_record, weapon_properties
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


def load_weapon(key: str | int, *, level: int | None = None, ascension: int | None = None,
                refinement: int = 1) -> WeaponBuild:
    """Level and ascension default to the weapon's cap (70/4 for one- and two-star weapons, else 90/6)."""
    progression = {name: value for name, value in (('level', level), ('ascension', ascension)) if value is not None}
    build = WeaponBuild(key=key, refinement=refinement, **progression)
    resolve_weapon_properties(build)
    return build


def resolve_weapon_properties(build: WeaponBuild):
    """Resolve a build's metadata, base stats and passive values."""
    return weapon_properties(build.key, build.level, build.ascension, build.refinement)


def weapon_stats(character, build):
    """Base weapon attributes, keyed by their actual stat type."""
    if build is None:
        return {}
    validate_weapon_target(character, build)
    meta, attack, specialized, _ = resolve_weapon_properties(build)
    if 'mainStatType' not in meta:
        return {'base_attack': attack}  # 一、二星武器没有副属性
    field = WEAPON_STAT_FIELDS[meta['mainStatType']]
    return {'base_attack': attack, field: specialized}


def weapon_summary(build):
    meta, attack, specialized, ranks = resolve_weapon_properties(build)
    from gi_simulator.extensions.registry import equipment_registration, resolve
    registration = equipment_registration(f'weapon:{build.key}')
    builder = resolve(registration.summary_builder)
    summary = {**build.model_dump(), 'id': meta['id'], 'name': meta['name'], 'rarity': meta['rarity'],
               'weapon_type': meta['weaponType'], 'base_attack': attack}
    if 'mainStatType' not in meta:
        # 一、二星武器没有副属性和被动。
        return {**summary, 'units': '固定值', 'passive': None}
    field = WEAPON_STAT_FIELDS[meta['mainStatType']]
    return {**summary, field: specialized if field == 'elemental_mastery' else specialized * 100,
            'units': '百分比以百分数表示，其余为固定值',
            'passive': {'name': meta['effectName'], 'description': passive_record(meta, build.refinement)['description'],
                        **(builder(ranks) if builder else {})}}
