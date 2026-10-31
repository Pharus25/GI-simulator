"""Describe the modifiers used by each component of an action."""
from .member_stats import collect_member_buffs


FLAT_FIELDS = {'flat_attack', 'flat_hp', 'flat_defense', 'elemental_mastery'}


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
    caster_buffs = collect_member_buffs(request, request.caster_index) if healings else []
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
        if effect.scaling_owner == 'target':
            details = describe(caster_buffs, ['healing_bonus'])
            details += '；目标属性 ' + describe(collect_member_buffs(request, item.target_index), [f'{stat}_percent', f'flat_{stat}'])
        incoming = describe(collect_member_buffs(request, item.target_index), ['incoming_healing_bonus'])
        lines.append(f'治疗「{item.healing.name}」→ {target.character.name}[{item.target_index}]：'
                     f'施法者 {details}；受治疗者 {incoming}')
    return lines


def event_log(effects):
    """Format every source uniformly; transition logs are distinct from used buffs."""
    lines = [f'状态[{e.source_id}] {e.key}: {e.operation}'
             + (f' amount={e.amount:g}' if e.amount is not None else '')
             + (f' duration={e.duration:g}s' if e.duration is not None else '')
             + (f' target={e.target_id}' if e.target_id is not None else '')
             for e in effects.state_events]
    lines.extend(f'新增效果[{e.source_id}] {e.buff.name} → {e.target}:{e.target_index}，{e.duration}s'
                 for e in effects.applied_effects)
    lines.extend(f'能量事件[{e.source_id}] {e.reason}: {e.kind}={e.amount:g}'
                 + ('（已应用到能量状态）' if e.applied else '（尚未应用到能量状态）')
                 for e in effects.energy_events)
    lines.extend(f'星扩散[{e.source_id}] 外部基础={e.base_damage:g} 附加基础={e.additive_base_damage:g}'
                 f' 暴伤增量={e.crit_damage_bonus:.0%} 擢升={e.elevation:.0%}' for e in effects.stellar_modifiers)
    return lines
