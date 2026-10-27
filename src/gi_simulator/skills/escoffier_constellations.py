"""Escoffier's explicit constellation triggers; no clock or random sampling.

Rules: genshin-db ChineseSimplified/constellations/escoffier.json.
C2 uses current source ATK and adds damage before the recipient's multipliers.
"""
from enka.enums.gi import Element

from gi_simulator.equipment import collect_buffs
from gi_simulator.data.constellations import load_constellations
from gi_simulator.engine.effects import active_buffs
from gi_simulator.engine.stats import resolve_stats, sum_buffs
from gi_simulator.models.actions import AppliedEffect, SkillAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import (
    ConstellationContext, ConstellationResult, constellation_level,
)

CHARACTER_ID = 10000112


def member_stats(request, index):
    member = request.party[index]
    return resolve_stats(member.character, sum_buffs([
        *active_buffs(member.buffs), *collect_buffs(member.character, artifacts=member.artifacts,
            weapon=member.weapon, off_field=index != request.active_index,
            equipment_state=request.equipment_states.get(member.character.id)),
    ]), weapon=member.weapon, include_weapon_buffs=False)


def prepare_constellations(request, effects):
    """Return a fresh report and initialize/consume cast and healing triggers."""
    source_index = next((i for i, m in enumerate(request.party)
                         if m.character.id == CHARACTER_ID), None)
    if source_index is None:
        return
    member = request.party[source_index]
    cons = constellation_level(member.character, member.constellation)
    ctx = (request.constellation_context.model_copy(deep=True)
           if request.constellation_context is not None else ConstellationContext())
    if (ctx.c2_stacks and cons < 2) or (ctx.c4_remaining and (cons < 4 or member.character.ascension < 1)) or (
        (ctx.c6_remaining or ctx.c6_ready) and cons < 6
    ):
        raise ValueError('Constellation context requires its source constellation and ascension')
    is_source_action = request.caster_index == source_index and isinstance(request.action, SkillAction)
    key = request.action.key if is_source_action else None
    if key == 'recovery_tick' and ctx.c4_mode == 'triggered' and cons < 4:
        raise ValueError('C4 trigger requires constellation 4')
    if cons == 0 and request.constellation_context is None and key != 'c6_followup':
        return
    report = ConstellationResult(context=ctx)
    effects.constellations = report
    if key in ('skill', 'burst') and cons >= 1 and member.character.ascension >= 4 and len(request.party) == 4 and all(
        m.character.element in (Element.CRYO, Element.HYDRO) for m in request.party
    ):
        name = load_constellations('escoffier')['c1']['name']
        for index in range(4):
            effect = AppliedEffect(effect_id='escoffier.c1', source_id=CHARACTER_ID,
                target='member', target_index=index, duration=15,
                buff=Buff(name=name, elemental_crit_damage={Element.CRYO: 60}))
            effects.immediate_effects.append(effect)
            effects.applied_effects.append(effect)
    if key == 'skill':
        ctx.c2_stacks = 5 if cons >= 2 else 0
        ctx.c6_remaining = 6 if cons >= 6 else 0
        ctx.c6_ready = False
        if cons >= 2:
            report.activated_durations['c2'] = 15
        if cons >= 6:
            report.activated_durations['c6'] = next(
                e.duration for e in effects.periodic_effects if e.effect_id == 'escoffier.cold_storage')
    if key == 'burst':
        ctx.c4_remaining = 7 if cons >= 4 and member.character.ascension >= 1 else 0
        if ctx.c4_remaining:
            report.activated_durations['c4'] = 15
    if key == 'recovery_tick' and cons >= 4:
        probability = min(1, max(0, member_stats(request, source_index)['crit_rate']))
        report.c4_mode = ctx.c4_mode
        report.c4_probability = probability if ctx.c4_remaining else 0
        if ctx.c4_mode == 'triggered':
            if not ctx.c4_remaining:
                raise ValueError('C4 trigger requires remaining recovery uses')
            effects.healing_multiplier = 2
            ctx.c4_remaining -= 1
            report.c4_consumed = 1
            report.energy_restored = 2
        elif ctx.c4_mode == 'expected' and ctx.c4_remaining:
            effects.healing_multiplier = 1 + probability
            report.expected_energy = 2 * probability
    if key == 'c6_followup':
        if cons < 6 or not ctx.c6_remaining or not ctx.c6_ready:
            raise ValueError('C6 follow-up requires C6, remaining uses and c6_ready confirmation')
        # A launched follow-up spends a use even if that projectile misses.
        ctx.c6_remaining -= 1
        ctx.c6_ready = False
        report.c6_consumed = 1


def c2_additive_damage(request, skill, report):
    if report is None or not report.context.c2_stacks:
        return 0
    caster = request.party[request.caster_index]
    if (not request.hit or caster.character.id == CHARACTER_ID
        or request.caster_index != request.active_index or skill.element != Element.CRYO
        or skill.damage_type not in ('normal', 'charged', 'plunge', 'skill', 'burst')):
        return 0
    source_index = next(i for i, m in enumerate(request.party) if m.character.id == CHARACTER_ID)
    report.context.c2_stacks -= 1
    report.c2_consumed += 1
    return 2.4 * member_stats(request, source_index)['attack']
