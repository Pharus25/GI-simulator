from typing import Any, Dict, Iterable

from enka.enums.gi import Element, FightPropType
from enka.models.gi import Character

from gi_simulator.models import Buff


BUFF_FIELDS = (
    "attack_percent", "flat_attack", "hp_percent", "flat_hp", "defense_percent",
    "flat_defense", "elemental_mastery", "energy_recharge", "crit_rate", "crit_damage", "damage_bonus",
    "all_elemental_damage_bonus", "resistance_shred",
    "defense_shred", "reaction_bonus", "healing_bonus", "incoming_healing_bonus", "shield_strength",
)


def sum_buffs(buffs: Iterable[Buff], damage_type=None) -> Dict[str, Any]:
    """Add all generic buff modifiers by field."""
    totals: Dict[str, Any] = {"elemental_damage_bonus": {}, "elemental_resistance_shred": {}, "elemental_crit_damage": {}}
    for buff in buffs:
        if buff.damage_types and damage_type not in buff.damage_types:
            continue
        for field in BUFF_FIELDS:
            totals[field] = totals.get(field, 0.0) + getattr(buff, field)
        for field in ("elemental_damage_bonus", "elemental_resistance_shred", "elemental_crit_damage"):
            for element, value in getattr(buff, field).items():
                element_totals = totals[field]
                element_totals[element] = element_totals.get(element, 0.0) + value
    return totals


def fight_value(character: Character, prop: FightPropType, default: float = 0.0) -> float:
    """Read a numeric Enka fight property, returning a default when absent."""
    fight_prop = character.stats.get(prop)
    return float(fight_prop.value) if fight_prop is not None else default


def resolve_stats(character: Character, buffs: Dict[str, float], *, weapon=None, off_field=False, equipment_state=None, include_weapon_buffs=True) -> Dict[str, float]:
    """Resolve Enka fight properties with simulation buffs applied."""
    from gi_simulator.equipment.weapons.builds import weapon_stats
    from gi_simulator.equipment.weapons.adapters import weapon_buffs

    equipment = weapon_stats(character, weapon)
    # Calculators already collected equipment modifiers together with artifact buffs.
    # Direct panel callers retain the original automatic weapon-passive behavior.
    if include_weapon_buffs:
        passive = sum_buffs(weapon_buffs(character, weapon, off_field=off_field, equipment_state=equipment_state))
        buffs = dict(buffs)
        for key, value in passive.items():
            if isinstance(value, dict):
                merged = dict(buffs.get(key, {}))
                for element, amount in value.items():
                    merged[element] = merged.get(element, 0) + amount
                buffs[key] = merged
            else:
                buffs[key] = buffs.get(key, 0) + value
    weapon_attack = equipment.get('base_attack', 0)
    weapon_crit_damage = equipment.get('crit_damage', 0)
    base_attack = fight_value(character, FightPropType.FIGHT_PROP_BASE_ATTACK) + weapon_attack
    attack_percent = fight_value(character, FightPropType.FIGHT_PROP_ATTACK_PERCENT)

    base_hp = fight_value(character, FightPropType.FIGHT_PROP_BASE_HP)
    hp_percent = fight_value(character, FightPropType.FIGHT_PROP_HP_PERCENT)

    base_defense = fight_value(character, FightPropType.FIGHT_PROP_BASE_DEFENSE)
    defense_percent = fight_value(character, FightPropType.FIGHT_PROP_DEFENSE_PERCENT)

    def baseline(final_prop, base, percent, flat_prop):
        if final_prop in character.stats:
            return fight_value(character, final_prop)
        return base * (1 + percent) + fight_value(character, flat_prop)

    return {
        "attack": baseline(FightPropType.FIGHT_PROP_CUR_ATTACK, base_attack, attack_percent,
                           FightPropType.FIGHT_PROP_ATTACK)
        + base_attack * buffs.get("attack_percent", 0)
        + buffs.get("flat_attack", 0),
        "hp": baseline(FightPropType.FIGHT_PROP_MAX_HP, base_hp, hp_percent, FightPropType.FIGHT_PROP_HP)
        + base_hp * (buffs.get("hp_percent", 0) + equipment.get('hp_percent', 0))
        + buffs.get("flat_hp", 0),
        "defense": baseline(FightPropType.FIGHT_PROP_CUR_DEFENSE, base_defense, defense_percent,
                            FightPropType.FIGHT_PROP_DEFENSE)
        + base_defense * buffs.get("defense_percent", 0)
        + buffs.get("flat_defense", 0),
        "elemental_mastery": fight_value(character, FightPropType.FIGHT_PROP_ELEMENT_MASTERY)
        + buffs.get("elemental_mastery", 0),
        "energy_recharge": fight_value(character, FightPropType.FIGHT_PROP_CHARGE_EFFICIENCY, 1.0)
        + buffs.get("energy_recharge", 0) + equipment.get('energy_recharge', 0),
        "shield_strength": buffs.get('shield_strength', 0),
        "healing_bonus": fight_value(character, FightPropType.FIGHT_PROP_HEAL_ADD)
        + buffs.get("healing_bonus", 0),
        "incoming_healing_bonus": fight_value(character, FightPropType.FIGHT_PROP_HEALED_ADD)
        + buffs.get("incoming_healing_bonus", 0),
        "physical_damage_bonus": fight_value(character, FightPropType.FIGHT_PROP_PHYSICAL_ADD_HURT)
        + buffs.get('elemental_damage_bonus', {}).get(Element.NONE, 0),
        "crit_rate": max(0.0, fight_value(character, FightPropType.FIGHT_PROP_CRITICAL, 0.05)
                         + buffs.get("crit_rate", 0) + equipment.get("crit_rate", 0)),
        "crit_damage": max(0.0, fight_value(character, FightPropType.FIGHT_PROP_CRITICAL_HURT, 0.5)
                           + buffs.get("crit_damage", 0) + weapon_crit_damage),
    }
