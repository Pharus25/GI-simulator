"""菲谢尔：奥兹召唤与攻击、至夜幻现、突破四圣裁之雷、命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/fischl.json、constellations/fischl.json。
奥兹的出现时机、攻击节奏与锁面板由按帧战斗处理；显式接口中施放战技即视为奥兹在场，爆发后由调用方执行
``oz_summon``，并用 ``oz_tick`` 动作结算每次攻击。突破一（满蓄力瞄准射击命中奥兹）不模拟（gcsim 同）。本地数据中没有魔女会（Hexerei）
相关效果，故不实现。
"""
from gi_simulator.engine.action_log import emit_trace
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.healing import Healing
from .definition import (CHARACTER_ID, DEFINITION, C4_NAME, C2_BONUS, C4_HEAL, C6_EXTRA_DURATION, OZ_FRAMES, SKILL_SPAWN,
                         A4_REACTIONS, A4_ELEMENT_REACTIONS)
from .models import FischlState

ID = CHARACTER_ID
SOURCE = 'character:fischl'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4', 'normal_attack_5',
                 'aimed_shot', 'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge')
NORMALS = BASIC_ATTACKS[:5]


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, FischlState())
    if not isinstance(state, FischlState):
        raise ValueError('Invalid Fischl state')


def oz_frames(member):
    """奥兹的存在帧数；六命延长 2 秒。"""
    return OZ_FRAMES + (C6_EXTRA_DURATION * 60 if cons_of(member) >= 6 else 0)


def summon_oz(state, effects, member, level, delay=0):
    """奥兹在场（``delay`` 帧后出现，存在时间自出现起算）。"""
    state.oz, state.oz_level = True, level
    effects.state_events.append(StateEvent(source_id=ID, key='fischl.oz', operation='refresh',
                                           duration=(delay + oz_frames(member)) / 60))
    record_rule('oz', True, '召唤奥兹', level=level)


def a4_triggered(request, event):
    """突破四：奥兹在场时当前场上角色触发雷元素相关反应。只读判定，限频由按帧战斗处理。"""
    _, member = owner(request)
    state = request.character_states.get(ID)
    if not isinstance(event, ReactionEvent) or member is None or state is None or not state.oz:
        return False
    if member.character.ascension < 4 or event.source_id != request.party[request.active_index].character.id:
        return False
    reaction = event.reaction.value
    electro = any(e.name.lower() == 'electro' for e in event.elements)
    return reaction in A4_REACTIONS or (reaction in A4_ELEMENT_REACTIONS and electro)


def apply_hit_modifiers(request, resolution, context, effects):
    """二命：召唤伤害额外提高 200% 攻击力（按天赋倍率乘区结算）。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key != 'skill':
        return
    _, member = owner(request)
    if cons_of(member) < 2:
        return
    base = resolution.skill.multiplier
    resolution.talent_multiplier *= (base + C2_BONUS / 100) / base
    record_rule('c2', True, '召唤伤害提高', bonus=C2_BONUS)


def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Fischl actions require Fischl as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    cons = cons_of(member)
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(key, level, 'final')]
        if key in NORMALS and cons >= 1 and not state.oz:
            effects.damages.append(DEFINITION.damage('c1', 10, 'final'))
            record_rule('c1', True, '奥兹不在场：鸦眼协同攻击')
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('skill', level, 'final')]
        summon_oz(state, effects, member, level, SKILL_SPAWN)
    elif key == 'skill_recast':
        if not state.oz:
            raise ValueError('Fischl skill_recast requires Oz on the field')
        record_rule('recast', True, '再次召唤奥兹')
    elif key == 'oz_tick':
        effects.damages = [DEFINITION.damage('oz_tick', state.oz_level, 'final')]
    elif key in ('a4', 'c6'):
        effects.damages = [DEFINITION.damage(key, 10, 'final')]
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst', level, 'final')]
        if cons >= 4:
            effects.damages.insert(0, DEFINITION.damage('c4', 10, 'final'))
            record_rule('c4', True, '施放至夜幻现：额外雷元素伤害')
    elif key == 'oz_summon':
        summon_oz(state, effects, member, DEFINITION.action_level(request, 'combat2'))
    elif key == 'c4_heal':
        if cons < 4:
            raise ValueError('Fischl c4_heal requires constellation 4')
        effects.healings.append(HealingEffect(target='caster', healing=Healing(
            name=C4_NAME, scaling_stat=ScalingStat.HP, multiplier=C4_HEAL)))
    else:
        raise ValueError(f'Unsupported Fischl action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

def expire_fischl(request, key):
    """推进指定状态的到期并返回新请求：``oz``（奥兹离场）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key != 'oz':
        raise ValueError(f'Unknown Fischl effect: {key}')
    state.oz = False
    record_rule('oz_end', True, '奥兹离场')
