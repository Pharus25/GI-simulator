"""钟离：动作效果、岩脊与原岩共鸣、玉璋护盾减抗与突破四；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/zhongli.json、constellations/zhongli.json。
玉璋护盾为岩元素护盾（ShieldEvent）；受击吸收、坚璧叠层（突破一）、被击破与六命治疗由按帧战斗处理（battle.py），坚璧的护盾强效在此作为队伍 Buff 提供；天星的石化不模拟。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ShieldEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (CHARACTER_ID, DEFINITION, STELE_NAME, SHIELD_NAME, A4_NAME, SHIELD_SHRED, A4_ATTACKS, A4_SKILL,
                         A4_BURST, C1_STELES, PRESS_STELE_FRAME, HOLD_FRAME, RESONANCE_INTERVAL, RESONANCE_TICKS,
                         SHRED_FRAMES, A1_FORTIFY, FORTIFY_NAME, HOLD_PARAMS)
from .models import ZhongliInputs, ZhongliState

ID = CHARACTER_ID
SOURCE = 'character:zhongli'
BASIC_ATTACKS = {
    **{f'normal_attack_{n}': (f'normal_attack_{n}',) for n in (1, 2, 3, 4, 6)},
    'normal_attack_5': ('normal_attack_5',) * 4,
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
A4_RATES = {**{key: A4_ATTACKS for key in BASIC_ATTACKS}, 'stele': A4_SKILL, 'resonance': A4_SKILL, 'hold': A4_SKILL,
            'burst': A4_BURST}
STELE_EFFECTS = ('zhongli.stele', 'zhongli.stele_2')
STELE_FRAMES = 1860  # 岩脊存在时间（帧）


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def own_key(request, skill):
    source = skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source.key


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, ZhongliState())
    if state.steles > max_steles(member):
        raise ValueError('Zhongli has more Stone Steles than allowed')


def max_steles(member):
    return C1_STELES if cons_of(member) >= 1 else 1


def apply_hit_modifiers(request, resolution, context, effects):
    """突破四：按钟离生命值上限追加伤害。"""
    key = own_key(request, resolution.skill)
    if key not in A4_RATES:
        return
    index, member = owner(request)
    if member.character.ascension < 4:
        return
    addition = resolve_member_stats(request, index)['hp'] * A4_RATES[key] / 100
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=A4_NAME, origin=origin('a4'), recipient_id=ID,
                                                values={'additive_base_damage': addition}, category='modifier'))


def new_stele(request, effects, state, member, level, stele_frame):
    """创造岩脊：达到上限时替换最早的一块（一命两块交替）。共鸣在创造时锁定面板。"""
    limit = max_steles(member)
    slot = state.next_stele if limit > 1 else 0
    state.next_stele = (slot + 1) % limit
    state.steles = min(limit, state.steles + 1)
    state.skill_level = level
    effects.damages.append(DEFINITION.damage('stele', level, 'final'))
    effects.periodic_effects.append(PeriodicEffect(
        effect_id=STELE_EFFECTS[slot], source_id=ID, name=STELE_NAME, target='enemy',
        duration=(stele_frame + STELE_FRAMES) / 60, snapshot=True,
        action=DEFINITION.action('resonance' if slot == 0 else 'resonance_2', level, 'final')))
    record_rule('stele', True, f'创造{STELE_NAME}', steles=state.steles, ticks=RESONANCE_TICKS,
                interval=RESONANCE_INTERVAL / 60)


def shield_shred(duration):
    """玉璋护盾的全抗性降低（按帧战斗中护盾被击破时以剩余时长重新施加）。"""
    return AppliedEffect(
        effect_id='zhongli.shield', source_id=ID, target='enemy', duration=duration, origin=origin('shield'),
        buff=register_buff_source(Buff(name=SHIELD_NAME, resistance_shred=SHIELD_SHRED), SOURCE, f'{SOURCE}.shield',
                                  owner_id=ID))


def jade_shield(request, effects, level, member_index):
    """玉璋护盾：记录吸收量，附近敌人全抗性降低 20%。"""
    index, _ = owner(request)
    hp = resolve_member_stats(request, index)['hp']
    absorption = DEFINITION.named_parameter('shield_flat', level) + DEFINITION.named_parameter('shield_hp', level) * hp
    duration = DEFINITION.named_parameter('shield_duration', level)
    effects.emitted_events.append(ShieldEvent(source_id=ID, element='geo', target_id=request.party[member_index].character.id,
                                              absorption=absorption, duration=duration))
    effects.applied_effects.append(shield_shred(SHRED_FRAMES / 60))
    record_rule('shield', True, f'形成{SHIELD_NAME}', absorption=absorption, shred=SHIELD_SHRED)



def collect_buffs(request, index):
    """突破一：坚璧使受玉璋护盾庇护的角色护盾强效提升（护盾强效只在护盾受击时读取受保护角色的数值）。"""
    state = request.character_states.get(ID)
    if state is None or not state.fortify_stacks:
        return []
    return [register_buff_source(Buff(name=FORTIFY_NAME, shield_strength=A1_FORTIFY * state.fortify_stacks),
                                 SOURCE, f'{SOURCE}.a1', owner_id=ID)]


def creates_stele(params, state, member):
    """长按是否创造新岩脊：岩脊未达上限，且未指定 ``nostele``（gcsim ``hold_nostele``）。"""
    unknown = set(params) - HOLD_PARAMS
    if unknown:
        raise ValueError(f'Zhongli skill_hold does not accept parameters: {", ".join(sorted(unknown))}')
    return state.steles < max_steles(member) and not params.get('nostele', 0)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'skill':
        new_stele(request, effects, state, member, DEFINITION.action_level(request, 'combat2'), PRESS_STELE_FRAME)
    elif key == 'skill_hold':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(DEFINITION.damage('hold', level, 'final'))
        if creates_stele(request.action.params, state, member):
            new_stele(request, effects, state, member, level, HOLD_FRAME)
        if not state.defer_shield:
            jade_shield(request, effects, level, request.caster_index)
    elif key in ('resonance', 'resonance_2'):
        inputs = request.character_inputs.get(ID)
        extra = inputs.resonating if isinstance(inputs, ZhongliInputs) else 0
        effects.damages.extend(DEFINITION.damage('resonance', state.skill_level, 'final') for _ in range(1 + extra))
    elif key == 'burst':
        effects.damages.append(DEFINITION.damage('burst', DEFINITION.action_level(request, 'combat3'), 'final'))
        if cons_of(member) >= 2:
            jade_shield(request, effects, DEFINITION.action_level(request, 'combat2'), request.active_index)
    else:
        raise ValueError(f'Unsupported Zhongli action: {key}')
    return effects


def stele_expired(request):
    """一块岩脊消失（按帧战斗在共鸣周期结束时调用）。"""
    state = request.character_states.get(ID)
    if state is not None and state.steles:
        state.steles -= 1
