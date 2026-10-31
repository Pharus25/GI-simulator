"""Furina skill definitions; explicit actions, without automatic scheduling."""

from gi_simulator.data.upstream import read_json
from gi_simulator.data.skill_data import read_damage_skill
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import SkillSource
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.constellations import burst_first_talent_level as talent_level

CHARACTER_ID = 10000089
_DAMAGE_COMPONENTS = {
    **{f"normal_attack_{i}": ("combat1", f"param{i}", "none", "attack", "normal") for i in range(1, 5)},
    "charged_attack": ("combat1", "param5", "none", "attack", "charged"),
    "plunge_collision": ("combat1", "param7", "none", "attack", "plunge"),
    "low_plunge": ("combat1", "param8", "none", "attack", "plunge"),
    "high_plunge": ("combat1", "param9", "none", "attack", "plunge"),
    "arkhe": ("combat1", "param10", "hydro", "attack", "normal"),
    "skill_initial": ("combat2", "param1", "hydro", "hp", "skill"),
    "usher": ("combat2", "param3", "hydro", "hp", "skill"),
    "chevalmarin": ("combat2", "param4", "hydro", "hp", "skill"),
    "crabaletta": ("combat2", "param5", "hydro", "hp", "skill"),
    "burst": ("combat3", "param1", "hydro", "hp", "burst"),
}


def parameter(combat, param, level):
    return read_json("stats/talents.json")["furina"][combat][param][level - 1]


def damage(key, level=10, level_mode="base"):
    rule = _DAMAGE_COMPONENTS[key]
    skill = read_damage_skill("furina", rule[:4], level=level)
    skill.damage_type = rule[4]
    skill.source = SkillSource(
        character_id=CHARACTER_ID, character_key="furina", key=key, level=level, level_mode=level_mode
    )
    return skill


def action(key, level=10, level_mode="base"):
    return SkillAction(
        character_id=CHARACTER_ID, character_key="furina", key=key, level=level, level_mode=level_mode
    )


def resolve_constellation_skill(skill, character, override=None):
    source = skill.source
    if source is None or source.character_id != character.id or source.character_key != "furina":
        return skill
    SkillSource.model_validate(source.model_dump())
    rule = _DAMAGE_COMPONENTS[source.key]
    level = talent_level(rule[0], source.level, constellation_level(character, override), source.level_mode)
    return skill.model_copy(deep=True, update={"multiplier": damage(source.key, level, "final").multiplier})


def build_effects(request):
    from .state import build_effects

    return build_effects(request)


def validate_data(directory):
    for rule in _DAMAGE_COMPONENTS.values():
        read_damage_skill("furina", rule[:4], directory=directory)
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
    from . import state
    return state
