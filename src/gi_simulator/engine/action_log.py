"""Describe the modifiers used by each component of an action."""
from gi_simulator.equipment import collect_buffs
from gi_simulator.models.buffs import Buff
from .effects import active_buffs


FLAT_FIELDS = {'flat_attack', 'flat_hp', 'flat_defense', 'elemental_mastery'}


def member_buffs(request, index):
    member = request.party[index]
    return [*active_buffs(member.buffs), *collect_buffs(
        member.character, artifacts=member.artifacts, weapon=member.weapon,
        off_field=index != request.active_index,
        equipment_state=request.equipment_states.get(member.character.id))]


def describe(buffs, fields, *, damage_type=None, element=None):
    entries = []
    for buff in buffs:
        if buff.damage_types and damage_type not in buff.damage_types:
            continue
        values = []
        for field in fields:
            value = getattr(buff, field)
            label = field
            if isinstance(value, dict):
                value = value.get(element, 0)
                label = f'{field}[{element.value}]' if element is not None else field
            if value:
                amount = f'{value:g}' if field in FLAT_FIELDS else f'{value * 100:g}%'
                values.append(f'{label}={amount}')
        if values:
            entries.append(f'{buff.name}（{", ".join(values)}）')
    return '；'.join(entries) or '无'


def damage_buff_line(skill, result, index, reaction, buff_trace):
    fields = [f'{skill.scaling_stat.value}_percent', f'flat_{skill.scaling_stat.value}',
              'crit_rate', 'crit_damage', 'elemental_crit_damage', 'damage_bonus',
              'elemental_damage_bonus', 'resistance_shred', 'elemental_resistance_shred', 'defense_shred']
    if skill.element.name != 'NONE':
        fields.append('all_elemental_damage_bonus')
    if reaction is not None:
        fields.extend(['elemental_mastery', 'reaction_bonus'])
    details = describe(buff_trace, fields, damage_type=skill.damage_type, element=skill.element)
    breakdown = result.breakdown
    if breakdown.talent_multiplier != 1:
        details += f'；角色倍率修正 ×{breakdown.talent_multiplier:g}'
    if breakdown.additive_base_damage:
        details += f'；外部附加基础伤害 {breakdown.additive_base_damage:g}'
    if breakdown.resource_multiplier:
        details += f'；资源附加倍率 {breakdown.resource_multiplier:.4%}'
    if breakdown.effective_talent_level is not None:
        details += f'；天赋等级 {breakdown.effective_talent_level}'
    details += f'；实际倍率 {breakdown.skill_multiplier:.4%}'
    return f'伤害段 {index + 1}「{skill.name}」：{details}'


def action_buff_log(request, effects, healings, *, damage_logs):
    caster_buffs = member_buffs(request, request.caster_index) if healings else []
    lines = list(damage_logs)
    healing_effects = [
        effect for effect in effects.healings
        for _ in (request.party if effect.target == 'party' else [None])
    ]
    for item, effect in zip(healings, healing_effects, strict=True):
        # Healing effects expand to targets in the same order as calculation.
        target = request.party[item.target_index]
        stat = effect.healing.scaling_stat.value
        details = describe(caster_buffs, [f'{stat}_percent', f'flat_{stat}', 'healing_bonus'])
        incoming = describe(member_buffs(request, item.target_index), ['incoming_healing_bonus'])
        lines.append(f'治疗「{item.healing.name}」→ {target.character.name}[{item.target_index}]：'
                     f'施法者 {details}；受治疗者 {incoming}')
    return lines
