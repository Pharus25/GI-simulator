"""Single-hit damage calculation, split into one helper per damage stage."""
from gi_simulator.engine.action_log import explained, emit_trace

from typing import Any, Mapping, Optional, Tuple

from enka.enums.gi import Element, FightPropType
from enka.models.gi import Character

from gi_simulator.engine.stats import fight_value, resolve_combat_stats
from gi_simulator.models import (
    DamageBreakdown,
    DamageResult,
    Reaction,
    SimulationRequest,
    Skill,
)


ELEMENT_DAMAGE_PROPS = {
    Element.PYRO: FightPropType.FIGHT_PROP_FIRE_ADD_HURT,
    Element.HYDRO: FightPropType.FIGHT_PROP_WATER_ADD_HURT,
    Element.ANEMO: FightPropType.FIGHT_PROP_WIND_ADD_HURT,
    Element.ELECTRO: FightPropType.FIGHT_PROP_ELEC_ADD_HURT,
    Element.DENDRO: FightPropType.FIGHT_PROP_GRASS_ADD_HURT,
    Element.CRYO: FightPropType.FIGHT_PROP_ICE_ADD_HURT,
    Element.GEO: FightPropType.FIGHT_PROP_ROCK_ADD_HURT,
}


def _scaling_stat_value(skill: Skill, stats: Mapping[str, float]) -> float:
    """Pick the resolved stat used by this skill's multiplier."""
    return stats[skill.scaling_stat.value]


def _element_damage_bonus(
    character: Character,
    element: Element,
    buff_totals: Mapping[str, Any],
    stats: Mapping[str, float],
) -> float:
    """Resolve physical or matching elemental damage bonuses."""
    bonuses = buff_totals.get("elemental_damage_bonus", {})
    if element == Element.NONE:
        # Physical damage uses Element.NONE; all-elemental bonuses do not apply.
        return stats['physical_damage_bonus']

    character_bonus = fight_value(character, ELEMENT_DAMAGE_PROPS[element])
    all_elemental_bonus = buff_totals.get("all_elemental_damage_bonus", 0.0)
    matching_element_bonus = bonuses.get(element, 0.0)
    return character_bonus + all_elemental_bonus + matching_element_bonus


def _damage_bonus_multiplier(
    character: Character,
    skill: Skill,
    buff_totals: Mapping[str, Any],
    stats: Mapping[str, float],
) -> float:
    """Add applicable damage bonuses into the game's damage-bonus multiplier."""
    element_bonus = _element_damage_bonus(character, skill.element, buff_totals, stats)
    # Elemental bonuses are combined here; physical bonuses use the stat snapshot.
    return (
        1.0
        + buff_totals.get("damage_bonus", 0.0)
        + element_bonus
    )


def _reaction_multiplier(
    reaction: Optional[Reaction],
    element: Element,
    mastery: float,
    reaction_bonus: float,
) -> float:
    """Calculate the Vaporize/Melt multiplier from the hit's damage element."""
    if reaction is None:
        return 1.0
    if reaction not in (Reaction.VAPORIZE, Reaction.MELT):
        raise ValueError('Skill damage supports only vaporize/melt; use ReactionEvent for other reactions')

    base_multipliers = {
        (Reaction.VAPORIZE, Element.PYRO): 1.5,
        (Reaction.VAPORIZE, Element.HYDRO): 2.0,
        (Reaction.MELT, Element.CRYO): 1.5,
        (Reaction.MELT, Element.PYRO): 2.0,
    }
    try:
        base_multiplier = base_multipliers[(reaction, element)]
    except KeyError as exc:
        raise ValueError(
            f"{reaction.value} cannot be triggered by a {element.name.lower()} hit"
        ) from exc

    mastery_bonus = 2.78 * mastery / (mastery + 1400) if mastery else 0.0
    return base_multiplier * (1 + mastery_bonus + reaction_bonus)


def _defense_multiplier(
    character_level: int, enemy_level: int, defense_shred: float
) -> float:
    """Calculate the level-based defense multiplier after defense reduction."""
    effective_shred = min(0.9, defense_shred)
    attacker_factor = character_level + 100
    enemy_factor = (enemy_level + 100) * (1 - effective_shred)
    return attacker_factor / (attacker_factor + enemy_factor)


def _resistance_multiplier(resistance: float) -> float:
    """Convert enemy resistance into its damage multiplier."""
    if resistance < 0:
        return 1 - resistance / 2
    if resistance < 0.75:
        return 1 - resistance
    return 1 / (4 * resistance + 1)


def _critical_results(
    non_critical: float, crit_rate: float, crit_damage: float
) -> Tuple[float, float, float]:
    """Return effective crit rate, critical damage, and expected damage."""
    effective_crit_rate = min(1.0, crit_rate)
    critical = non_critical * (1 + crit_damage)
    expected = non_critical * (1 + effective_crit_rate * crit_damage)
    return effective_crit_rate, critical, expected


@explained('calculate_damage')
def calculate_damage(request: SimulationRequest, *, buff_trace: list | None = None) -> DamageResult:
    """Calculate one hit by resolving stats, multipliers, and crit outcomes."""
    from gi_simulator.skills import resolve_damage_skill, effective_talent_level

    request.check_equipment()
    skill = resolve_damage_skill(request.skill, request.character, request.constellation)
    character = request.character

    # 1. Merge active buffs and resolve the attacker's final combat stats.
    resolved = resolve_combat_stats(
        character, request.buffs, weapon=request.weapon, artifacts=request.artifacts,
        equipment_state=request.equipment_state, off_field=request.off_field, damage_type=skill.damage_type, element=skill.element,
        usage_fields=[f'{skill.scaling_stat.value}_percent', f'flat_{skill.scaling_stat.value}',
            'crit_rate', 'crit_damage', 'damage_bonus', 'resistance_shred', 'defense_shred',
            'elemental_damage_bonus', 'elemental_resistance_shred', 'elemental_crit_damage',
            *(['all_elemental_damage_bonus'] if skill.element != Element.NONE else []),
            *(['elemental_mastery', 'reaction_bonus'] if request.reaction else [])])
    buff_totals, stats = resolved.totals, resolved.stats

    # 2. Calculate the skill's raw damage before damage multipliers.
    scaling_value = _scaling_stat_value(skill, stats)
    raw_damage = scaling_value * (skill.multiplier + request.resource_multiplier) * request.talent_multiplier + request.additive_base_damage

    # 3. Resolve the shared damage, reaction, defense, and resistance multipliers.
    damage_bonus = _damage_bonus_multiplier(
        character, skill, buff_totals, stats
    )
    reaction = _reaction_multiplier(
        request.reaction,
        skill.element,
        stats["elemental_mastery"],
        buff_totals.get("reaction_bonus", 0.0),
    )
    defense = _defense_multiplier(
        character.level,
        request.enemy.level,
        buff_totals.get("defense_shred", 0.0),
    )
    effective_resistance = (
        request.enemy.resistance - buff_totals.get("resistance_shred", 0.0)
        - buff_totals.get("elemental_resistance_shred", {}).get(skill.element, 0.0)
    )
    resistance = _resistance_multiplier(effective_resistance)

    # 4. Combine the multipliers to obtain the non-critical result.
    non_critical = raw_damage * damage_bonus * reaction * defense * resistance

    # 5. Derive critical and expected damage from the non-critical result.
    elemental_crit = buff_totals.get('elemental_crit_damage', {}).get(skill.element, 0)
    stats['crit_damage'] = max(0, stats['crit_damage'] + elemental_crit)
    crit_rate, critical, expected = _critical_results(
        non_critical, stats["crit_rate"], stats["crit_damage"]
    )

    talent_level = effective_talent_level(request.skill, character, request.constellation)
    emit_trace('damage_resolved', str(character.id), skill=skill.name,
               effective_talent_level=talent_level,
               non_critical=non_critical, critical=critical, expected=expected,
               raw_damage=raw_damage, damage_bonus=damage_bonus, reaction=reaction,
               defense=defense, resistance=resistance)
    if buff_trace is not None:
        buff_trace.extend(resolved.buffs)
    return DamageResult(
        non_critical=non_critical,
        critical=critical,
        expected=expected,
        effective_crit_rate=crit_rate,
        effective_crit_damage=stats["crit_damage"],
        breakdown=DamageBreakdown(
            effective_talent_level=talent_level,
            resource_multiplier=request.resource_multiplier, talent_multiplier=request.talent_multiplier,
            additive_base_damage=request.additive_base_damage,
            scaling_stat=skill.scaling_stat,
            scaling_stat_value=scaling_value,
            skill_multiplier=skill.multiplier,
            damage_bonus_multiplier=damage_bonus,
            reaction_multiplier=reaction,
            defense_multiplier=defense,
            resistance_multiplier=resistance,
        ),
    )
