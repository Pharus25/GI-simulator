"""Weapon construction, base attributes, and summaries."""
from gi_simulator.data.weapons import weapon_properties, HEALING_BUFF_DURATION
from gi_simulator.models.weapons import WeaponBuild, validate_weapon_target


def load_weapon(key: str | int, *, level: int = 90, ascension: int = 6, refinement: int = 1) -> WeaponBuild:
    build = WeaponBuild(key=key, level=level, ascension=ascension, refinement=refinement)
    _properties(build)
    return build


def _properties(build):
    checked = WeaponBuild.model_validate(build.model_dump())
    return weapon_properties(checked.key, checked.level, checked.ascension, checked.refinement)


def weapon_stats(character, build):
    """Base weapon attributes, keyed by their actual stat type."""
    if build is None:
        return {}
    validate_weapon_target(character, build)
    meta, attack, specialized, _ = _properties(build)
    field = {'FIGHT_PROP_CRITICAL': 'crit_rate', 'FIGHT_PROP_CRITICAL_HURT': 'crit_damage',
             'FIGHT_PROP_CHARGE_EFFICIENCY': 'energy_recharge', 'FIGHT_PROP_HP_PERCENT': 'hp_percent'}[meta['mainStatType']]
    return {'base_attack': attack, field: specialized}


def weapon_summary(build):
    meta, attack, specialized, ranks = _properties(build)
    if build.key in ('favoniussword', 'thrillingtalesofdragonslayers'):
        field = 'energy_recharge' if build.key == 'favoniussword' else 'hp_percent'
        passive = ({'probability': ranks[0] / 100, 'cooldown': ranks[1], 'particles': 3}
                   if build.key == 'favoniussword' else {'attack_percent': ranks[0], 'duration': 10, 'cooldown': 20})
        return {**build.model_dump(), 'id': meta['id'], 'name': meta['name'], 'rarity': meta['rarity'],
                'weapon_type': meta['weaponType'], 'base_attack': attack, field: specialized * 100,
                'units': '百分比以百分数表示，其余为固定值',
                'passive': {'name': meta['effectName'], 'description': meta[f'r{build.refinement}']['description'], **passive}}
    if build.key == 'splendoroftranquilwaters':
        return {**build.model_dump(), 'name': meta['name'], 'base_attack': attack,
                'crit_damage': specialized * 100, 'passive': {'description': meta[f'r{build.refinement}']['description'],
                'skill_bonus_per_stack': ranks[0], 'hp_percent_per_stack': ranks[1]}}
    if build.key == 'azurelight':
        return {**build.model_dump(), 'id': meta['id'], 'name': meta['name'],
                'weapon_type': meta['weaponType'], 'base_attack': attack, 'crit_rate': specialized * 100,
                'units': '百分比以百分数表示，其余为固定值',
                'passive': {'name': meta['effectName'], 'description': meta[f'r{build.refinement}']['description'],
                            'attack_percent': ranks[0], 'zero_energy_attack_percent': ranks[1],
                            'zero_energy_crit_damage': ranks[2], 'duration': 12}}
    return {**build.model_dump(), 'id': meta['id'], 'name': meta['name'],
            'weapon_type': meta['weaponType'], 'base_attack': attack,
            'crit_damage': specialized * 100, 'units': '百分比以百分数表示，其余为固定值',
            'passive': {'name': meta['effectName'], 'description': meta[f'r{build.refinement}']['description'],
                        'attack_percent': ranks[0], 'off_field_attack_percent': ranks[1],
                        'healing_attack_percent': ranks[2], 'healing_duration': HEALING_BUFF_DURATION}}
