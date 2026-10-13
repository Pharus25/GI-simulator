"""Small native Enka Character fixtures for simulator tests."""

from enka.enums.gi import Element, FightPropType
from enka.models.gi import Character, FightProp


STAT_PROPS = {
    "base_attack": FightPropType.FIGHT_PROP_BASE_ATTACK,
    "attack_percent": FightPropType.FIGHT_PROP_ATTACK_PERCENT,
    "flat_attack": FightPropType.FIGHT_PROP_ATTACK,
    "base_hp": FightPropType.FIGHT_PROP_BASE_HP,
    "hp_percent": FightPropType.FIGHT_PROP_HP_PERCENT,
    "flat_hp": FightPropType.FIGHT_PROP_HP,
    "base_defense": FightPropType.FIGHT_PROP_BASE_DEFENSE,
    "defense_percent": FightPropType.FIGHT_PROP_DEFENSE_PERCENT,
    "flat_defense": FightPropType.FIGHT_PROP_DEFENSE,
    "elemental_mastery": FightPropType.FIGHT_PROP_ELEMENT_MASTERY,
    "crit_rate": FightPropType.FIGHT_PROP_CRITICAL,
    "crit_damage": FightPropType.FIGHT_PROP_CRITICAL_HURT,
    "damage_bonus": FightPropType.FIGHT_PROP_ADD_HURT,
    "pyro_bonus": FightPropType.FIGHT_PROP_FIRE_ADD_HURT,
    "physical_bonus": FightPropType.FIGHT_PROP_PHYSICAL_ADD_HURT,
}


def make_character(**values):
    level = values.pop("level", 90)
    element = values.pop("element", Element.PYRO)
    defaults = {
        "base_attack": 100,
        "base_hp": 1000,
        "base_defense": 500,
        "crit_rate": 0.05,
        "crit_damage": 0.5,
    }
    defaults.update(values)
    stats = {
        STAT_PROPS[name]: FightProp(type=STAT_PROPS[name], value=value)
        for name, value in defaults.items()
    }
    return Character.model_construct(
        id=1,
        name="Test Character",
        level=level,
        element=element,
        stats=stats,
    )
