from typing import Any, Dict, Iterable

from enka.enums.gi import FightPropType
from enka.models.gi import Character

from gi_simulator.models import Buff


BUFF_FIELDS = (
    "attack_percent", "flat_attack", "hp_percent", "flat_hp", "defense_percent",
    "flat_defense", "elemental_mastery", "crit_rate", "crit_damage", "damage_bonus",
    "all_elemental_damage_bonus", "resistance_shred",
    "defense_shred", "reaction_bonus", "healing_bonus", "incoming_healing_bonus",
)


def sum_buffs(buffs: Iterable[Buff]) -> Dict[str, Any]:
    """Add all generic buff modifiers by field."""
    totals: Dict[str, Any] = {"elemental_damage_bonus": {}, "elemental_resistance_shred": {}}
    for buff in buffs:
        for field in BUFF_FIELDS:
            totals[field] = totals.get(field, 0.0) + getattr(buff, field)
        for field in ("elemental_damage_bonus", "elemental_resistance_shred"):
            for element, value in getattr(buff, field).items():
                element_totals = totals[field]
                element_totals[element] = element_totals.get(element, 0.0) + value
    return totals


def fight_value(character: Character, prop: FightPropType, default: float = 0.0) -> float:
    """Read a numeric Enka fight property, returning a default when absent."""
    fight_prop = character.stats.get(prop)
    return float(fight_prop.value) if fight_prop is not None else default


def resolve_stats(character: Character, buffs: Dict[str, float]) -> Dict[str, float]:
    """Resolve Enka fight properties with simulation buffs applied."""
    base_attack = fight_value(character, FightPropType.FIGHT_PROP_BASE_ATTACK)
    attack_percent = fight_value(character, FightPropType.FIGHT_PROP_ATTACK_PERCENT)

    base_hp = fight_value(character, FightPropType.FIGHT_PROP_BASE_HP)
    hp_percent = fight_value(character, FightPropType.FIGHT_PROP_HP_PERCENT)

    base_defense = fight_value(character, FightPropType.FIGHT_PROP_BASE_DEFENSE)
    defense_percent = fight_value(character, FightPropType.FIGHT_PROP_DEFENSE_PERCENT)

    return {
        "attack": base_attack * (1 + attack_percent + buffs.get("attack_percent", 0))
        + buffs.get("flat_attack", 0),
        "hp": base_hp * (1 + hp_percent + buffs.get("hp_percent", 0))
        + buffs.get("flat_hp", 0),
        "defense": base_defense * (1 + defense_percent + buffs.get("defense_percent", 0))
        + buffs.get("flat_defense", 0),
        "elemental_mastery": fight_value(character, FightPropType.FIGHT_PROP_ELEMENT_MASTERY)
        + buffs.get("elemental_mastery", 0),
        "energy_recharge": fight_value(character, FightPropType.FIGHT_PROP_CHARGE_EFFICIENCY, 1.0),
        "healing_bonus": fight_value(character, FightPropType.FIGHT_PROP_HEAL_ADD)
        + buffs.get("healing_bonus", 0),
        "incoming_healing_bonus": fight_value(character, FightPropType.FIGHT_PROP_HEALED_ADD)
        + buffs.get("incoming_healing_bonus", 0),
        "physical_damage_bonus": fight_value(character, FightPropType.FIGHT_PROP_PHYSICAL_ADD_HURT),
        "crit_rate": max(0.0, fight_value(character, FightPropType.FIGHT_PROP_CRITICAL, 0.05)
                         + buffs.get("crit_rate", 0)),
        "crit_damage": max(0.0, fight_value(character, FightPropType.FIGHT_PROP_CRITICAL_HURT, 0.5)
                           + buffs.get("crit_damage", 0)),
    }
