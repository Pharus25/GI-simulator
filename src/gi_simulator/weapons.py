"""Weapon loading, independent stat modifiers and healing-triggered effects."""
from gi_simulator.data.weapons import weapon_properties, HEALING_BUFF_DURATION
from gi_simulator.models.weapons import WeaponBuild, validate_weapon_target


def load_weapon(key: str | int, *, level: int = 90, ascension: int = 6, refinement: int = 1) -> WeaponBuild:
    build = WeaponBuild(key=key, level=level, ascension=ascension, refinement=refinement)
    _properties(build)
    return build


def _properties(build):
    checked = WeaponBuild.model_validate(build.model_dump())
    return weapon_properties(checked.key, checked.level, checked.ascension, checked.refinement)


def weapon_modifiers(character, build, *, off_field=False):
    """Return base ATK, crit damage ratio and passive ATK ratio, without mutation."""
    if build is None:
        return 0.0, 0.0, 0.0
    validate_weapon_target(character, build)
    _, attack, specialized, ranks = _properties(build)
    return attack, specialized, (ranks[0] + (ranks[1] if off_field else 0)) / 100


def healing_weapon_effects(request, healings):
    """Only the healer's weapon triggers; newly returned effects apply next action."""
    from gi_simulator.models import AppliedEffect, Buff

    caster = request.party[request.caster_index]
    if caster.weapon is None or not healings:
        return []
    _, _, _, ranks = _properties(caster.weapon)
    targets = {request.caster_index, *(healing.target_index for healing in healings)}
    return [AppliedEffect(
        effect_id='symphonistofscents.sweet_echo', source_id=caster.character.id,
        target='member', target_index=index, duration=HEALING_BUFF_DURATION,
        buff=Buff(name='甘美回奏', attack_percent=ranks[2]),
    ) for index in sorted(targets)]


def weapon_summary(build):
    meta, attack, specialized, ranks = _properties(build)
    return {**build.model_dump(), 'id': meta['id'], 'name': meta['name'],
            'weapon_type': meta['weaponType'], 'base_attack': attack,
            'crit_damage': specialized * 100, 'units': '百分比以百分数表示，其余为固定值',
            'passive': {'name': meta['effectName'], 'description': meta[f'r{build.refinement}']['description'],
                        'attack_percent': ranks[0], 'off_field_attack_percent': ranks[1],
                        'healing_attack_percent': ranks[2], 'healing_duration': HEALING_BUFF_DURATION}}
