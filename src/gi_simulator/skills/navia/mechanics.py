"""娜维娅：裂晶弹片、玫瑰晶弹、流涌之刃、金花礼炮与支援炮击、突破天赋与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/navia.json、constellations/navia.json；触发时机、限频与帧数参考 gcsim。
单目标模型：敌人位于正前方，玫瑰晶弹全部命中（5/7/9/11 枚对应基础伤害的 120%/140%/166.6%/200%）。裂晶弹片来自
结晶护盾事件（队伍角色拾取晶片，``ShieldEvent(shield_type='crystallize')``）、月结晶反应（1 秒一次）与炮击命中
（2.4 秒一次）；弹片的 300 秒持续时间不模拟（gcsim 同）。重击未实现（gcsim 未实现）。

射击的增伤（超出 3 枚每枚 15%、二命暴击率、六命暴击伤害）同样作用于本次射击唤出的流涌之刃（gcsim 同）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, ShieldEvent, StateEvent
from .definition import (CHARACTER_ID, DEFINITION, SHRAPNEL_MAX, SHRAPNEL_COUNTED, LUNAR_GAIN_INTERVAL, SHOT_COUNTS,
                         A1_DURATION, A1_BONUS, A4_ATTACK, A4_MAX_STACKS, A4_ELEMENTS, C1_ENERGY,
                         C2_CRIT_RATE, C4_SHRED, C4_DURATION, C6_CRIT_DAMAGE, A1_NAME, A4_NAME, C1_NAME, C2_NAME,
                         C4_NAME, C6_NAME, SHRAPNEL_NAME)
from .models import NaviaState

ID = CHARACTER_ID
SOURCE = 'character:navia'
NORMALS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_4')
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
SKILL_CASTS = ('skill', 'skill_hold')
A1_TYPES = ('normal', 'charged', 'plunge')
SHOT_KEYS = ('shot_5', 'shot_7', 'shot_9', 'shot_11', 'arkhe')
BURST_KEYS = ('burst', 'cannon', 'c2_cannon')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation='refresh', duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'navia.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, NaviaState())


def _context(request):
    _, member = owner(request)
    return member, request.character_states.get(ID)


# ---- 裂晶弹片 ---------------------------------------------------------------------------------

def gain_shrapnel(state, reason):
    """积攒 1 枚裂晶弹片（至多 6 枚）；返回是否增加。"""
    if state.shrapnel >= SHRAPNEL_MAX:
        record_rule('shrapnel', False, f'{SHRAPNEL_NAME}已满', reason=reason)
        return False
    state.shrapnel += 1
    record_rule('shrapnel', True, f'积攒{SHRAPNEL_NAME}', reason=reason, shrapnel=state.shrapnel)
    return True


def on_event(request, event, effects):
    """拾取结晶晶片（结晶护盾）积攒弹片；队伍触发月结晶时积攒弹片（每 1 秒至多一次）。"""
    member, state = _context(request)
    if member is None or state is None:
        return
    if isinstance(event, ShieldEvent) and event.shield_type == 'crystallize':
        gain_shrapnel(state, 'crystallize_shard')
    elif isinstance(event, ReactionEvent) and event.reaction == Reaction.LUNAR_CRYSTALLIZE:
        if not state.lunar_gain_ready:
            record_rule('shrapnel', False, '月结晶积攒限频中')
            return
        state.lunar_gain_ready = False
        state_event(effects, 'lunar_gain', duration=LUNAR_GAIN_INTERVAL)
        gain_shrapnel(state, 'lunar_crystallize')


def shot_bonuses(member, count):
    """射击消耗 ``count`` 枚弹片时的增伤：超出 3 枚每枚 15%、二命暴击率（至多 3 枚）、六命超出部分暴击伤害。"""
    excess = max(0, count - SHRAPNEL_COUNTED)
    cons = cons_of(member)
    bonus = DEFINITION.named_parameter('excess_bonus', 1) * 100 * excess
    crit_rate = C2_CRIT_RATE * min(count, SHRAPNEL_COUNTED) if cons >= 2 else 0
    crit_damage = C6_CRIT_DAMAGE * excess if cons >= 6 else 0
    return bonus, crit_rate, crit_damage


# ---- 伤害与增益 --------------------------------------------------------------------------------

def _own_key(resolution):
    source = resolution.skill.source
    return source.key if source is not None and source.character_id == ID else None


def apply_hit_modifiers(request, resolution, context, effects):
    """突破一：窗口内普攻 / 重击 / 下落转为岩元素并增伤 40%；晶弹与流涌之刃按消耗的弹片增伤。"""
    key = _own_key(resolution)
    if key is None:
        return
    member, state = _context(request)
    skill = resolution.skill
    if skill.damage_type in A1_TYPES and state.a1 and member.character.ascension >= 1:
        if skill.element != Element.GEO:
            resolution.skill = skill.model_copy(update={'element': Element.GEO})
        resolution.buffs.append(_buff('a1', name=A1_NAME, damage_bonus=A1_BONUS))
    elif key in SHOT_KEYS:
        count = state.fired if key != 'arkhe' or state.blade_shrapnel is None else state.blade_shrapnel
        bonus, crit_rate, crit_damage = shot_bonuses(member, count)
        if bonus:
            resolution.buffs.append(_buff('skill', name=f'{SHRAPNEL_NAME}·超出{SHRAPNEL_COUNTED}枚', damage_bonus=bonus))
        if crit_rate:
            resolution.buffs.append(_buff('c2', name=C2_NAME, crit_rate=crit_rate))
        if crit_damage:
            resolution.buffs.append(_buff('c6', name=C6_NAME, crit_damage=crit_damage))


def gain_from_burst(state, effects, reason):
    """炮击命中积攒弹片，每 2.4 秒至多一次。"""
    if not state.burst_gain_ready:
        return
    state.burst_gain_ready = False
    state_event(effects, 'burst_gain', duration=DEFINITION.named_parameter('burst_gain_interval', 1))
    gain_shrapnel(state, reason)


def after_hit(request, resolution, context, effects, health_events):
    """炮击命中积攒弹片；四命：元素爆发命中降低岩元素抗性；流涌之刃命中后清除沿用的弹片数。"""
    key = _own_key(resolution)
    if not context.hit or key is None:
        return
    member, state = _context(request)
    if key == 'arkhe':
        state.blade_shrapnel = None
    if key not in BURST_KEYS:
        return
    gain_from_burst(state, effects, key)
    if cons_of(member) >= 4:
        effects.applied_effects.append(AppliedEffect(
            effect_id='navia.c4', source_id=ID, target='enemy', duration=C4_DURATION,
            buff=_buff('c4', name=C4_NAME, elemental_resistance_shred={Element.GEO: C4_SHRED})))
        record_rule('c4', True, '元素爆发命中：岩元素抗性降低', shred=C4_SHRED)


def collect_buffs(request, index):
    """突破四：队伍每名火 / 雷 / 冰 / 水元素角色使娜维娅攻击力 +20%（至多 2 层）。只读。"""
    own, member = owner(request)
    if member is None or index != own or member.character.ascension < 4:
        return []
    stacks = min(A4_MAX_STACKS, sum(m.character.element.name.lower() in A4_ELEMENTS for m in request.party))
    return [_buff('a4', name=A4_NAME, attack_percent=A4_ATTACK * stacks)] if stacks else []


# ---- 动作 ------------------------------------------------------------------------------------

def fire(request, effects, member, state):
    """射击：消耗全部弹片（六命返还超出 3 枚的部分），打出玫瑰晶弹；突破一窗口、一命回能。"""
    count = state.shrapnel
    shots = SHOT_COUNTS[min(count, SHRAPNEL_COUNTED)]
    level = DEFINITION.action_level(request, 'combat2')
    effects.damages = [DEFINITION.damage(f'shot_{shots}', level, 'final')]
    state.fired = count
    cons = cons_of(member)
    state.shrapnel = max(0, count - SHRAPNEL_COUNTED) if cons >= 6 else 0
    state.c2_ready = cons >= 2
    record_rule('skill', True, f'消耗{SHRAPNEL_NAME}射击', consumed=count, shots=shots, remaining=state.shrapnel)
    if member.character.ascension >= 1:
        state.a1 = True
        state_event(effects, 'a1', duration=A1_DURATION)
        record_rule('a1', True, '射击：普攻、重击与下落攻击转为岩元素伤害', duration=A1_DURATION)
    used = min(count, SHRAPNEL_COUNTED)
    if cons >= 1 and used:
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                                 amount=C1_ENERGY * used, reason=C1_NAME))
        record_rule('c1', True, '消耗弹片：恢复元素能量（爆发冷却缩短由按帧适配器处理）', energy=C1_ENERGY * used)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in NORMALS or key in PLUNGES:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(key, level, 'final')]
    elif key == 'normal_attack_3':
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(key, level, 'final') for _ in range(3)]
    elif key in SKILL_CASTS:
        fire(request, effects, member, state)
    elif key == 'arkhe':
        effects.damages = [DEFINITION.damage('arkhe', DEFINITION.action_level(request, 'combat2'), 'final')]
    elif key in BURST_KEYS:
        if key == 'c2_cannon':
            state.c2_ready = False
        effects.damages = [DEFINITION.damage(key, DEFINITION.action_level(request, 'combat3'), 'final')]
    else:
        raise ValueError(f'Unsupported Navia action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('a1', 'burst_gain', 'lunar_gain')


def expire_navia(request, key):
    """推进指定状态的到期并返回新请求。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'a1':
        state.a1 = False
    elif key == 'burst_gain':
        state.burst_gain_ready = True
    elif key == 'lunar_gain':
        state.lunar_gain_ready = True
    else:
        raise ValueError(f'Unknown Navia effect: {key}')
