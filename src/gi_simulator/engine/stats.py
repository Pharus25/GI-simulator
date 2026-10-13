from typing import Dict, Iterable

from gi_simulator.models import Buff, CharacterBuild, StatBonus


BUFF_FIELDS = (
    "attack_percent", "flat_attack", "hp_percent", "flat_hp", "defense_percent",
    "flat_defense", "crit_rate", "crit_damage", "damage_bonus",
    "elemental_damage_bonus", "physical_damage_bonus", "resistance_shred",
    "defense_shred", "reaction_bonus",
)


def sum_buffs(buffs: Iterable[Buff]) -> Dict[str, float]:
    """Add all generic buff modifiers by field."""
    totals: Dict[str, float] = {}
    for buff in buffs:
        for field in BUFF_FIELDS:
            totals[field] = totals.get(field, 0.0) + getattr(buff, field)
    return totals


def resolve_stats(character: CharacterBuild, buffs: Dict[str, float]) -> Dict[str, float]:
    """Resolve build stats after additive percentage and flat modifiers."""
    gear_stats = {field: 0.0 for field in (
        "attack_percent", "flat_attack", "hp_percent", "flat_hp", "defense_percent",
        "flat_defense", "elemental_mastery", "crit_rate", "crit_damage",
        "damage_bonus", "elemental_damage_bonus", "physical_damage_bonus",
    )}
    bonuses = []
    if character.weapon is not None:
        bonuses.append(character.weapon.secondary_stats)
    for artifact in character.artifacts:
        bonuses.append(artifact.main_stat)
        bonuses.extend(artifact.substats)
    for bonus in bonuses:
        for field in gear_stats:
            gear_stats[field] += getattr(bonus, field)
    base_attack = character.base_attack + (character.weapon.base_attack if character.weapon else 0)
    return {
        "attack": base_attack * (1 + character.attack_percent + gear_stats["attack_percent"] + buffs.get("attack_percent", 0))
        + character.flat_attack + gear_stats["flat_attack"] + buffs.get("flat_attack", 0),
        "hp": character.base_hp * (1 + character.hp_percent + gear_stats["hp_percent"] + buffs.get("hp_percent", 0))
        + character.flat_hp + gear_stats["flat_hp"] + buffs.get("flat_hp", 0),
        "defense": character.base_defense * (1 + character.defense_percent + gear_stats["defense_percent"] + buffs.get("defense_percent", 0))
        + character.flat_defense + gear_stats["flat_defense"] + buffs.get("flat_defense", 0),
        "elemental_mastery": character.elemental_mastery + gear_stats["elemental_mastery"],
        "crit_rate": max(0.0, character.crit_rate + gear_stats["crit_rate"] + buffs.get("crit_rate", 0)),
        "crit_damage": max(0.0, character.crit_damage + gear_stats["crit_damage"] + buffs.get("crit_damage", 0)),
        "damage_bonus": character.damage_bonus + gear_stats["damage_bonus"],
        "elemental_damage_bonus": character.elemental_damage_bonus + gear_stats["elemental_damage_bonus"],
        "physical_damage_bonus": character.physical_damage_bonus + gear_stats["physical_damage_bonus"],
    }
