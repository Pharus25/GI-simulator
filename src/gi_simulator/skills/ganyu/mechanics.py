"""甘雨：动作效果、唯此一心、天地交泰与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/ganyu.json、constellations/ganyu.json。
冰莲的嘲讽与耐久不模拟；冰棱是否命中由调用方（显式接口默认命中）或按帧战斗决定。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .definition import (CHARACTER_ID, DEFINITION, BURST_NAME, A1_NAME, A4_NAME, C1_NAME, C4_NAME, A1_CRIT_RATE,
                         A1_DURATION, A4_CRYO_BONUS, C1_SHRED, C1_DURATION, C1_ENERGY, C4_BONUS, C4_INTERVAL, C4_MAX,
                         C4_LINGER, C6_DURATION, BURST_START, SHARD_INTERVAL, SHARD_COUNT, A4_LINGER_FRAMES)
from .models import GanyuState

ID = CHARACTER_ID
SOURCE = 'character:ganyu'
BASIC_ATTACKS = {key: (key,) for key in (
    'normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4', 'normal_attack_5', 'normal_attack_6',
    'aimed_shot', 'charged_attack_1', 'plunge_collision', 'low_plunge', 'high_plunge')}
FROSTFLAKE = ('frostflake', 'frostflake_bloom')
# 四命：每 3 秒（10 枚冰棱）提高一层，第一枚冰棱即为第一层（gcsim）。
C4_TICKS = round(C4_INTERVAL * 60 / SHARD_INTERVAL)
# 冰灵珠状态覆盖到最后一枚冰棱后的天地交泰持续时间。
BURST_STATE_SECONDS = (BURST_START + SHARD_INTERVAL * (SHARD_COUNT - 1) + A4_LINGER_FRAMES) / 60


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, duration=None, operation='refresh'):
    effects.state_events.append(StateEvent(source_id=ID, key=f'ganyu.{key}', operation=operation, duration=duration))


def own_key(request, skill):
    source = skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source.key


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, GanyuState())
    if not isinstance(state, GanyuState):
        raise ValueError('Invalid Ganyu state')
    if state.c4_stacks and cons_of(member) < 4:
        raise ValueError('Ganyu C4 stacks require constellation 4')
    if state.c6 and cons_of(member) < 6:
        raise ValueError('Ganyu C6 requires constellation 6')


# ---- Buff 与命中修正 -------------------------------------------------------------------------

def collect_buffs(request, index):
    """四命：全队对领域内敌人的增伤（突破四随每枚冰棱授予，见 shard_tick）。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return []
    result = []
    if state.c4_stacks:
        result.append(_buff('c4', name=C4_NAME, damage_bonus=C4_BONUS * state.c4_stacks))
    return result


def apply_hit_modifiers(request, resolution, context, effects):
    """突破一：上一支霜华矢发射后 5 秒内，本次霜华矢与霜华绽发暴击率提高 20%。"""
    if own_key(request, resolution.skill) not in FROSTFLAKE:
        return
    _, member = owner(request)
    state = request.character_states[ID]
    if member.character.ascension < 1 or not state.a1_shot:
        return
    resolution.buffs.append(_buff('a1', name=A1_NAME, crit_rate=A1_CRIT_RATE))
    record_rule('a1', True, '霜华矢暴击率提高', crit_rate=A1_CRIT_RATE)


def after_hit(request, resolution, context, effects, health_events):
    """一命：霜华矢或霜华绽发命中时降低敌人冰抗，每次重击恢复一次能量。"""
    if not context.hit or own_key(request, resolution.skill) not in FROSTFLAKE:
        return
    _, member = owner(request)
    if cons_of(member) < 1:
        return
    state = request.character_states[ID]
    effects.applied_effects.append(AppliedEffect(
        effect_id='ganyu.c1', source_id=ID, target='enemy', duration=C1_DURATION, origin=origin('c1'),
        buff=_buff('c1', name=C1_NAME, elemental_resistance_shred={Element.CRYO: C1_SHRED})))
    if state.c1_pending:
        state.c1_pending = False
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=C1_ENERGY,
                                                 reason=C1_NAME))
    record_rule('c1', True, '霜华矢降低冰元素抗性', shred=C1_SHRED)


# ---- 动作 ------------------------------------------------------------------------------------

def frostflake(request, effects, state, member):
    level = DEFINITION.action_level(request, 'combat1')
    effects.damages = [DEFINITION.damage(key, level, 'final') for key in FROSTFLAKE]
    state.a1_shot = state.a1 and member.character.ascension >= 1
    state.c1_pending = cons_of(member) >= 1
    if state.c6:
        state.c6 = False
        record_rule('c6', True, '霜华矢无需蓄力')
        state_event(effects, 'c6', operation='clear')
    if member.character.ascension >= 1:
        state.a1 = True
        state_event(effects, 'a1', A1_DURATION)


def shard_tick(request, effects, state, member):
    """每枚冰棱：计数，突破四授予场上角色冰伤加成，四命每 10 枚提高一层并刷新 3 秒保留时间。"""
    if not state.burst:
        raise ValueError('Celestial Shower is not active')
    state.shards += 1
    effects.damages = [DEFINITION.damage('shard', state.burst_level, 'final')]
    if member.character.ascension >= 4:
        # 突破四：每枚冰棱给当时的场上角色 1 秒冰伤加成，切人后保留在原角色身上（gcsim）。
        effects.applied_effects.append(AppliedEffect(
            effect_id='ganyu.a4', source_id=ID, target='member', target_index=request.active_index,
            duration=A4_LINGER_FRAMES / 60, origin=origin('a4'),
            buff=_buff('a4', name=A4_NAME, elemental_damage_bonus={Element.CRYO: A4_CRYO_BONUS})))
    if cons_of(member) >= 4:
        if (state.shards - 1) % C4_TICKS == 0:
            state.c4_stacks = min(C4_MAX // C4_BONUS, state.c4_stacks + 1)
        state_event(effects, 'c4', C4_LINGER)


def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Ganyu actions require Ganyu as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'charged_attack':
        frostflake(request, effects, state, member)
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage(k, level, 'final') for k in ('lotus', 'lotus_bloom')]
        if cons_of(member) >= 6:
            state.c6 = True
            state_event(effects, 'c6', C6_DURATION)
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst, state.burst_level, state.shards = True, level, 0
        state_event(effects, 'burst', BURST_STATE_SECONDS)
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='ganyu.burst', source_id=ID, name=BURST_NAME, target='enemy',
            duration=(BURST_START + SHARD_INTERVAL * SHARD_COUNT) / 60, snapshot=True,
            action=DEFINITION.action('burst_shard', level, 'final')))
        record_rule('burst', True, '召唤冰灵珠', duration=DEFINITION.named_parameter('burst_duration', level))
    elif key == 'burst_shard':
        shard_tick(request, effects, state, member)
    else:
        raise ValueError(f'Unsupported Ganyu action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('a1', 'burst', 'c4', 'c6')


def expire_ganyu(request, key):
    """清除指定状态并返回新请求：a1、burst、c4 或 c6。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'a1':
        state.a1 = False
    elif key == 'burst':
        state.burst, state.shards = False, 0
    elif key == 'c4':
        state.c4_stacks = 0
    elif key == 'c6':
        state.c6 = False
    else:
        raise ValueError(f'Unknown Ganyu effect: {key}')
