"""Single-hit damage calculation, split into one helper per damage stage."""
from gi_simulator.engine.action_log import explained, emit_trace

from typing import Any, Mapping, Tuple

from enka.enums.gi import Element, FightPropType
from enka.models.gi import Character

from gi_simulator.engine.stats import fight_value, resolve_combat_stats
from gi_simulator.engine.reactions import amplifying_multiplier, additive_base_damage, modifier_totals
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionDamageResult
from .buff_usage import scaling_fields, modifier_usages, hit_modifier_usages
from gi_simulator.models import (
    DamageBreakdown,
    DamageResult,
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


def _defense_multiplier(
    character_level: int, enemy_level: int, defense_shred: float, defense_ignore: float = 0.0
) -> float:
    """Calculate the level-based defense multiplier after defense reduction and defense ignore."""
    effective_shred = min(0.9, defense_shred)
    attacker_factor = character_level + 100
    enemy_factor = (enemy_level + 100) * (1 - effective_shred) * (1 - min(1.0, defense_ignore))
    return attacker_factor / (attacker_factor + enemy_factor)


def resistance_multiplier(resistance: float) -> float:
    """Convert enemy resistance into its damage multiplier."""
    if resistance < 0:
        return 1 - resistance / 2
    if resistance < 0.75:
        return 1 - resistance
    return 1 / (4 * resistance + 1)


def critical_results(
    non_critical: float, crit_rate: float, crit_damage: float
) -> Tuple[float, float, float]:
    """Return effective crit rate, critical damage, and expected damage."""
    effective_crit_rate = max(0.0, min(1.0, crit_rate))
    critical = non_critical * (1 + crit_damage)
    expected = non_critical * (1 + effective_crit_rate * crit_damage)
    return effective_crit_rate, critical, expected


# Compatibility for callers of the original private helpers.
_resistance_multiplier = resistance_multiplier
_critical_results = critical_results


@explained('calculate_damage')
def calculate_damage(request: SimulationRequest, *, buff_trace: list | None = None) -> DamageResult | ReactionDamageResult:
    """Calculate one hit by resolving stats, multipliers, and crit outcomes."""
    from gi_simulator.skills import resolve_damage_skill, effective_talent_level

    request.check_equipment()
    skill = resolve_damage_skill(request.skill, request.character, request.constellation)
    character = request.character

    # 1. Merge active buffs and resolve the attacker's final combat stats.
    resolved = resolve_combat_stats(
        character, request.buffs, weapon=request.weapon, artifacts=request.artifacts,
        equipment_state=request.equipment_state, off_field=request.off_field, damage_type=skill.damage_type, element=skill.element,
        equipment_snapshot=request.equipment_snapshot,
        live_equipment=(None if request.live_off_field is None
                        else (request.live_equipment_state, request.live_off_field)),
        usage_fields=None if skill.reaction_damage else [*sorted(scaling_fields(skill.scaling_stat.value)),
            'crit_rate', 'crit_damage', 'damage_bonus', 'resistance_shred', 'defense_shred', 'defense_ignore',
            'elemental_damage_bonus', 'elemental_resistance_shred', 'elemental_crit_damage',
            *(['all_elemental_damage_bonus'] if skill.element != Element.NONE else []),
            *(['elemental_mastery'] if request.reaction else []),
            *(['reaction_bonus'] if request.reaction in (Reaction.VAPORIZE, Reaction.MELT) else [])])
    buff_totals, stats = resolved.totals, resolved.stats

    # 2. Calculate the skill's raw damage before damage multipliers.
    scaling_value = _scaling_stat_value(skill, stats)
    if skill.reaction_damage is not None:
        from gi_simulator.models.reactions import ReactionDamageRequest
        from gi_simulator.engine.reaction_runtime import contributor_from_snapshot
        from gi_simulator.engine.reactions import calculate_reaction_damage
        # Generic skill additions/bonuses do not become lunar/stellar modifiers.
        direct = ReactionDamageRequest(reaction=skill.reaction_damage, element=skill.element, origin='direct',
            contributors=[contributor_from_snapshot(character, resolved, request.enemy,
                element=skill.element, base_damage=scaling_value * skill.multiplier,
                scaling_stat=skill.scaling_stat.value)])
        if buff_trace is not None:
            buff_trace.extend(resolved.buffs)
        return calculate_reaction_damage(direct)
    if skill.fixed_damage is not None:
        return _fixed_damage_result(request, skill, buff_totals, stats, resolved, buff_trace)
    reaction_mods = modifier_totals(buff_totals.get('reaction_modifiers', []), request.reaction, 'direct', skill.element)
    additive = 0.
    if request.reaction in (Reaction.AGGRAVATE, Reaction.SPREAD):
        required = Element.ELECTRO if request.reaction == Reaction.AGGRAVATE else Element.DENDRO
        if skill.element != required:
            raise ValueError(f'{request.reaction.value} requires a {required.name.lower()} hit')
        mastery = stats['elemental_mastery'] if request.reaction_mastery is None else request.reaction_mastery
        additive = additive_base_damage(request.reaction, character.level, mastery, reaction_mods['damage_bonus'])
    raw_damage = (scaling_value * (skill.multiplier + request.resource_multiplier) * request.talent_multiplier
                  + request.additive_base_damage + additive)

    # 3. Resolve the shared damage, reaction, defense, and resistance multipliers.
    damage_bonus = _damage_bonus_multiplier(
        character, skill, buff_totals, stats
    )
    reaction = amplifying_multiplier(
        request.reaction if request.reaction in (Reaction.VAPORIZE, Reaction.MELT) else None,
        skill.element,
        stats["elemental_mastery"],
        buff_totals.get("reaction_bonus", 0.0) + reaction_mods['damage_bonus'],
    )
    defense = _defense_multiplier(
        character.level,
        request.enemy.level,
        buff_totals.get("defense_shred", 0.0),
        buff_totals.get("defense_ignore", 0.0),
    )
    effective_resistance = (
        request.enemy.resistance_for(skill.element) - buff_totals.get("resistance_shred", 0.0)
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
        buff_usages=[*resolved.buff_usages,
            *(modifier_usages(buff_totals.get('reaction_modifiers', []), request.reaction, 'direct',
                skill.element, character.id, reaction_mods, fields={'damage_bonus'}) if request.reaction else []),
            *hit_modifier_usages(request, character.id)],
        non_critical=non_critical,
        critical=critical,
        expected=expected,
        effective_crit_rate=crit_rate,
        effective_crit_damage=stats["crit_damage"],
        breakdown=DamageBreakdown(
            reaction=request.reaction,
            additive_reaction_damage=additive,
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


def _fixed_damage_result(request, skill, buff_totals, stats, resolved, buff_trace):
    """固定伤害：只乘敌人抗性区（含减抗），不计防御、增伤、增幅反应与暴击。"""
    effective_resistance = (
        request.enemy.resistance_for(skill.element) - buff_totals.get("resistance_shred", 0.0)
        - buff_totals.get("elemental_resistance_shred", {}).get(skill.element, 0.0)
    )
    resistance = _resistance_multiplier(effective_resistance)
    amount = skill.fixed_damage * resistance
    emit_trace('damage_resolved', str(request.character.id), skill=skill.name, non_critical=amount, critical=amount,
               expected=amount, raw_damage=skill.fixed_damage, resistance=resistance, fixed=True)
    if buff_trace is not None:
        buff_trace.extend(resolved.buffs)
    shred = {'resistance_shred', 'elemental_resistance_shred'}
    return DamageResult(
        buff_usages=[u for u in resolved.buff_usages if shred & set(u.values)],
        non_critical=amount, critical=amount, expected=amount, effective_crit_rate=0, effective_crit_damage=0,
        breakdown=DamageBreakdown(
            additive_base_damage=skill.fixed_damage, scaling_stat=skill.scaling_stat, scaling_stat_value=0,
            skill_multiplier=0, damage_bonus_multiplier=1, reaction_multiplier=1, defense_multiplier=1,
            resistance_multiplier=resistance,
        ),
    )
