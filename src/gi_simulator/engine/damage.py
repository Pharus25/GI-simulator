from enka.enums.gi import Element, FightPropType

from gi_simulator.engine.stats import fight_value, resolve_stats, sum_buffs
from gi_simulator.models import DamageBreakdown, DamageResult, Reaction, ScalingStat, SimulationRequest


def _resistance_multiplier(resistance: float) -> float:
    if resistance < 0:
        return 1 - resistance / 2
    if resistance < 0.75:
        return 1 - resistance
    return 1 / (4 * resistance + 1)


def _reaction_multiplier(reaction, mastery: float, reaction_bonus: float) -> float:
    if reaction is None:
        return 1.0
    base = 1.5 if reaction == Reaction.VAPORIZE else 2.0
    mastery_bonus = 2.78 * mastery / (mastery + 1400) if mastery else 0.0
    return base * (1 + mastery_bonus + reaction_bonus)


def calculate_damage(request: SimulationRequest) -> DamageResult:
    """Calculate a single hit with additive bonuses, reaction, defense, and resistance."""
    character = request.character
    buff_totals = sum_buffs(request.team.buffs)
    stats = resolve_stats(character, buff_totals)
    scaling_values = {
        ScalingStat.ATTACK: stats["attack"],
        ScalingStat.HP: stats["hp"],
        ScalingStat.DEFENSE: stats["defense"],
    }
    scaling_value = scaling_values[request.skill.scaling_stat]
    raw_damage = scaling_value * request.skill.multiplier

    if request.skill.element == Element.NONE:
        element_bonus = buff_totals.get("elemental_damage_bonus", {}).get(Element.NONE, 0)
    else:
        elemental_bonus_props = {
            Element.PYRO: FightPropType.FIGHT_PROP_FIRE_ADD_HURT,
            Element.HYDRO: FightPropType.FIGHT_PROP_WATER_ADD_HURT,
            Element.ANEMO: FightPropType.FIGHT_PROP_WIND_ADD_HURT,
            Element.ELECTRO: FightPropType.FIGHT_PROP_ELEC_ADD_HURT,
            Element.DENDRO: FightPropType.FIGHT_PROP_GRASS_ADD_HURT,
            Element.CRYO: FightPropType.FIGHT_PROP_ICE_ADD_HURT,
            Element.GEO: FightPropType.FIGHT_PROP_ROCK_ADD_HURT,
        }
        element_bonus = fight_value(character, elemental_bonus_props[request.skill.element])
        element_bonus += buff_totals.get("all_elemental_damage_bonus", 0)
        element_bonus += buff_totals.get("elemental_damage_bonus", {}).get(request.skill.element, 0)
    damage_bonus_multiplier = 1 + stats["damage_bonus"] + element_bonus + buff_totals.get("damage_bonus", 0)
    reaction_multiplier = _reaction_multiplier(
        request.reaction, stats["elemental_mastery"], buff_totals.get("reaction_bonus", 0)
    )

    defense_shred = min(1.0, buff_totals.get("defense_shred", 0))
    defense_multiplier = (character.level + 100) / (
        character.level + 100 + (request.enemy.level + 100) * (1 - defense_shred)
    )
    effective_resistance = request.enemy.resistance - buff_totals.get("resistance_shred", 0)
    resistance_multiplier = _resistance_multiplier(effective_resistance)
    non_critical = raw_damage * damage_bonus_multiplier * reaction_multiplier * defense_multiplier * resistance_multiplier

    crit_rate = min(1.0, stats["crit_rate"])
    crit_damage = stats["crit_damage"]
    critical = non_critical * (1 + crit_damage)
    expected = non_critical * (1 + crit_rate * crit_damage)

    return DamageResult(
        non_critical=non_critical,
        critical=critical,
        expected=expected,
        effective_crit_rate=crit_rate,
        effective_crit_damage=crit_damage,
        breakdown=DamageBreakdown(
            scaling_stat=request.skill.scaling_stat,
            scaling_stat_value=scaling_value,
            skill_multiplier=request.skill.multiplier,
            raw_damage=raw_damage,
            damage_bonus_multiplier=damage_bonus_multiplier,
            reaction_multiplier=reaction_multiplier,
            defense_multiplier=defense_multiplier,
            resistance_multiplier=resistance_multiplier,
        ),
    )
