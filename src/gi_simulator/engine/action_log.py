"""Describe the modifiers used by each component of an action."""
from gi_simulator.artifacts import artifact_buffs
from gi_simulator.models.buffs import Buff
from gi_simulator.weapons import weapon_modifiers
from .effects import active_buffs


FLAT_FIELDS = {'flat_attack', 'flat_hp', 'flat_defense', 'elemental_mastery'}


def member_buffs(request, index):
    member = request.party[index]
    buffs = [*active_buffs(member.buffs), *artifact_buffs(member.artifacts, member.character)]
    _, _, attack = weapon_modifiers(
        member.character, member.weapon, off_field=index != request.active_index,
    )
    if attack:
        buffs.append(Buff(name='武器攻击力被动（含当前前后台条件）', attack_percent=attack * 100))
    return buffs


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


def action_buff_log(request, effects, healings):
    caster_buffs = member_buffs(request, request.caster_index)
    lines = []
    if request.hit:
        for index, skill in enumerate(effects.damages):
            fields = [f'{skill.scaling_stat.value}_percent', f'flat_{skill.scaling_stat.value}',
                      'crit_rate', 'crit_damage', 'elemental_crit_damage', 'damage_bonus',
                      'elemental_damage_bonus', 'resistance_shred',
                      'elemental_resistance_shred', 'defense_shred']
            if skill.element.name != 'NONE':
                fields.append('all_elemental_damage_bonus')
            if request.reaction is not None:
                fields.extend(['elemental_mastery', 'reaction_bonus'])
            details = describe([*caster_buffs, *active_buffs(request.enemy_buffs)], fields,
                               damage_type=skill.damage_type, element=skill.element)
            lines.append(f'伤害段 {index + 1}「{skill.name}」：{details}')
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
