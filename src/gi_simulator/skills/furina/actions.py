"""Furina skill definitions; explicit actions, without automatic scheduling."""

from gi_simulator.data.upstream import read_json

from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

from gi_simulator.catalog.characters import FURINA

CHARACTER_ID = FURINA.character_id

# Percentage points, matching Healing.multiplier's public input units.
PASSIVE_HEAL_PERCENT = 2
C6_HEAL_PERCENT = 4

DEFINITION = CharacterDefinition.for_character(FURINA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'arkhe': DamageComponent('combat1', 'param10', 'hydro', 'attack', 'normal'),
    'skill_initial': DamageComponent('combat2', 'param1', 'hydro', 'hp', 'skill'),
    'usher': DamageComponent('combat2', 'param3', 'hydro', 'hp', 'skill'),
    'chevalmarin': DamageComponent('combat2', 'param4', 'hydro', 'hp', 'skill'),
    'crabaletta': DamageComponent('combat2', 'param5', 'hydro', 'hp', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'hydro', 'hp', 'burst'),
}, talent_upgrades={'combat2': 5, 'combat3': 3}, extra_parameters={
    'singer_heal_percent': ('combat2', 'param9'),
    'singer_heal_flat': ('combat2', 'param10'),
})
_DAMAGE_COMPONENTS = DEFINITION.components
talent_level = DEFINITION.talent_level


def parameter(combat, param, level):
    return DEFINITION.parameter(combat, param, level)


def damage(key, level=10, level_mode='base'):
    return DEFINITION.damage(key, level, level_mode)


def action(key, level=10, level_mode="base"):
    return DEFINITION.action(key, level, level_mode)


def resolve_constellation_skill(skill, character, override=None):
    return DEFINITION.resolve_skill(skill, character, override)


def build_effects(request):
    from .state import build_effects

    return build_effects(request)


def validate_data(directory):
    DEFINITION.validate_components(directory)
    import hashlib, json

    for kind, signature in RULE_SIGNATURES.items():
        record = read_json(f"ChineseSimplified/{kind}/furina.json", directory)
        descriptions = {
            k: v["description"] for k, v in record.items() if isinstance(v, dict) and "description" in v
        }
        actual = hashlib.sha256(
            json.dumps(descriptions, ensure_ascii=False, sort_keys=True).encode()
        ).hexdigest()
        if actual != signature:
            raise ValueError("Furina descriptions changed; review mechanics")


RULE_SIGNATURES = {
    "talents": "c41657e595866a548925908281f8063ae0708b7357cfed797b1aa4279e79858a",
    "constellations": "2719a897f9e9c57d764286b5904977ef36960bc5a1c46b979c62737615a4ae25",
}


def normal_attack_1(*, level=10, level_mode="base"):
    return damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level=10, level_mode="base"):
    return damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level=10, level_mode="base"):
    return damage("normal_attack_3", level, level_mode)


def normal_attack_4(*, level=10, level_mode="base"):
    return damage("normal_attack_4", level, level_mode)


def charged_attack(*, level=10, level_mode="base"):
    return damage("charged_attack", level, level_mode)


def plunge_collision(*, level=10, level_mode="base"):
    return damage("plunge_collision", level, level_mode)


def low_plunge(*, level=10, level_mode="base"):
    return damage("low_plunge", level, level_mode)


def high_plunge(*, level=10, level_mode="base"):
    return damage("high_plunge", level, level_mode)


def arkhe(*, level=10, level_mode="base"):
    return damage("arkhe", level, level_mode)


def skill_initial(*, level=10, level_mode="base"):
    return damage("skill_initial", level, level_mode)


def usher(*, level=10, level_mode="base"):
    return damage("usher", level, level_mode)


def chevalmarin(*, level=10, level_mode="base"):
    return damage("chevalmarin", level, level_mode)


def crabaletta(*, level=10, level_mode="base"):
    return damage("crabaletta", level, level_mode)


def burst(*, level=10, level_mode="base"):
    return damage("burst", level, level_mode)


def cast_normal_attack_1(*, level=10, level_mode="base"):
    return action("normal_attack_1", level, level_mode)


def cast_normal_attack_2(*, level=10, level_mode="base"):
    return action("normal_attack_2", level, level_mode)


def cast_normal_attack_3(*, level=10, level_mode="base"):
    return action("normal_attack_3", level, level_mode)


def cast_normal_attack_4(*, level=10, level_mode="base"):
    return action("normal_attack_4", level, level_mode)


def cast_charged_attack(*, level=10, level_mode="base"):
    return action("charged_attack", level, level_mode)


def cast_plunge_collision(*, level=10, level_mode="base"):
    return action("plunge_collision", level, level_mode)


def cast_low_plunge(*, level=10, level_mode="base"):
    return action("low_plunge", level, level_mode)


def cast_high_plunge(*, level=10, level_mode="base"):
    return action("high_plunge", level, level_mode)


def cast_arkhe(*, level=10, level_mode="base"):
    return action("arkhe", level, level_mode)


def cast_skill(*, level=10, level_mode="base"):
    return action("skill", level, level_mode)


def cast_usher(*, level=10, level_mode="base"):
    return action("usher", level, level_mode)


def cast_chevalmarin(*, level=10, level_mode="base"):
    return action("chevalmarin", level, level_mode)


def cast_crabaletta(*, level=10, level_mode="base"):
    return action("crabaletta", level, level_mode)


def cast_burst(*, level=10, level_mode="base"):
    return action("burst", level, level_mode)


def cast_singer_tick(*, level=10, level_mode="base"):
    return action("singer_tick", level, level_mode)


def cast_passive_tick(*, level=10, level_mode="base"):
    return action("passive_tick", level, level_mode)


def cast_c6_healing_tick(*, level=10, level_mode="base"):
    return action("c6_healing_tick", level, level_mode)


def combat_hooks():
    from . import state as hooks
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=hooks.HOOK_ORDER,
        after_action=hooks.after_action,
        after_hit=hooks.after_hit,
        before_hit=hooks.before_hit,
        buffs=hooks.buffs,
        initialize=hooks.initialize,
        on_health_events=hooks.on_health_events)
