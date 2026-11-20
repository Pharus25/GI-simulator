"""神里绫华：动作效果、霰步附魔、霜见雪关扉与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/kamisatoayaka.json、constellations/kamisatoayaka.json；
未写明的细节（霰步附着量、爆发锁面板时机、六命清除时序）参考 gcsim。
重击按单个敌人结算三段剑风；不计算体力消耗与突破四的体力恢复。
"""
from enka.enums.gi import Element
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffOrigin
from gi_simulator.engine.action_log import register_buff_source
from .actions import cast_frostflake_bloom, cast_frostflake_cut
from .definition import (CHARACTER_ID, DEFINITION, A1_NAME, A4_NAME, C2_NAME, C4_NAME, C6_NAME,
                         FROSTFLAKE_NAME, INFUSION_DURATION, INFUSION_DAMAGE_TYPES, A1_DAMAGE_BONUS, A1_DURATION,
                         A1_DAMAGE_TYPES, A4_CRYO_BONUS, A4_DURATION, C2_EXTRA_FROSTFLAKES, C2_DAMAGE_RATIO,
                         C4_DEFENSE_SHRED, C4_DURATION, C6_CHARGED_BONUS, C6_CLEAR_DELAY)
from .models import AyakaState

ID = CHARACTER_ID
SOURCE = 'character:kamisatoayaka'

BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',),
    'normal_attack_4': ('normal_attack_4',) * 3,
    'normal_attack_5': ('normal_attack_5',),
    'charged_attack': ('charged_attack',) * 3,
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'ayaka.{key}', operation=operation,
                                           duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, AyakaState())
    if not isinstance(state, AyakaState):
        raise ValueError('Invalid Ayaka state')
    cons = cons_of(member)
    if state.c6_ready is None:
        # 六命：战斗开始时已持有薄冰舞踏（gcsim 同）。
        state.c6_ready = cons >= 6
    if (state.c6_ready or state.c6_clearing) and cons < 6:
        raise ValueError('Usurahi Butou requires constellation 6')


# ---- 霰步与附魔 -------------------------------------------------------------------------

def start_infusion(request, effects, state):
    state.infusion = True
    record_rule('senho', True, '霰步结束：施加冰元素附着并获得冰元素附魔', duration=INFUSION_DURATION)
    state_event(effects, 'infusion', 'refresh', INFUSION_DURATION)


def infuse(state, skill):
    """附魔期间普通攻击、重击与下落攻击的物理伤害转为冰元素伤害。"""
    if state.infusion and skill.damage_type in INFUSION_DAMAGE_TYPES and skill.element == Element.NONE:
        return skill.model_copy(update={'element': Element.CRYO})
    return skill


def apply_a4(request, resolution, context, effects):
    """突破四：霰步的寒冰命中敌人后获得冰元素伤害加成。"""
    skill = resolution.skill
    if (request.party[request.caster_index].character.id != ID or skill.source is None
            or skill.source.character_id != ID or skill.source.key != 'senho' or not context.hit):
        return
    index, member = owner(request)
    if member.character.ascension < 4:
        record_rule('a4', False, '未解锁突破四天赋')
        return
    record_rule('a4', True, '霰步的寒冰命中敌人，获得冰元素伤害加成', bonus=A4_CRYO_BONUS)
    effects.applied_effects.append(AppliedEffect(
        effect_id='ayaka.a4', source_id=ID, target='member', target_index=index, duration=A4_DURATION,
        buff=_buff('a4', name=A4_NAME, elemental_damage_bonus={Element.CRYO: A4_CRYO_BONUS}), origin=origin('a4')))


# ---- 元素战技 ---------------------------------------------------------------------------

def grant_a1(request, effects, member):
    if member.character.ascension < 1:
        record_rule('a1', False, '未解锁突破一天赋')
        return
    index, _ = owner(request)
    record_rule('a1', True, '施放冰华后普通攻击与重击增伤', bonus=A1_DAMAGE_BONUS, duration=A1_DURATION)
    effect = AppliedEffect(effect_id='ayaka.a1', source_id=ID, target='member', target_index=index,
                           duration=A1_DURATION, origin=origin('a1'),
                           buff=_buff('a1', name=A1_NAME, damage_bonus=A1_DAMAGE_BONUS,
                                      damage_types=list(A1_DAMAGE_TYPES)))
    effects.immediate_effects.append(effect)
    effects.applied_effects.append(effect)


# ---- 元素爆发：霜见雪关扉 ---------------------------------------------------------------

def open_frostflake(request, effects, state, level, base_level):
    duration = DEFINITION.named_parameter('burst_duration', level)
    state.frostflake_active, state.frostflake_level = True, level
    record_rule('frostflake', True, '放出霜见雪关扉：持续切割，结束时绽放', duration=duration, level=level)
    state_event(effects, 'frostflake', 'refresh', duration)
    mode = request.action.level_mode
    # 首跳与间隔见 battle_timings.json periods；两者都在开始切割时锁定面板（gcsim 同）。
    for effect_id, action in (('ayaka.frostflake_cut', cast_frostflake_cut(level=base_level, level_mode=mode)),
                              ('ayaka.frostflake_bloom', cast_frostflake_bloom(level=base_level, level_mode=mode))):
        effects.periodic_effects.append(PeriodicEffect(
            effect_id=effect_id, source_id=ID, name=FROSTFLAKE_NAME, target='enemy', duration=duration,
            action=action, interval=None, snapshot=True))


def frostflake_damages(request, effects, key, cons):
    """一次切割或绽放：二命追加两股百分之二十的小型霜见雪关扉，四命在伤害后降低敌人防御。"""
    state = request.character_states[ID]
    component = 'burst_cut' if key == 'frostflake_cut' else 'burst_bloom'
    main = DEFINITION.damage(component, state.frostflake_level, 'final')
    effects.damages.append(main)
    if cons >= 2:
        for _ in range(C2_EXTRA_FROSTFLAKES):
            mini = DEFINITION.damage(f'{component}_c2', state.frostflake_level, 'final')
            effects.damages.append(mini.model_copy(update={'name': f'{mini.name}·{C2_NAME}'}))
    if cons >= 4:
        record_rule('c4', True, '霜见雪关扉造成伤害，敌人防御力降低', shred=C4_DEFENSE_SHRED)
        effects.applied_effects.append(AppliedEffect(
            effect_id='ayaka.c4', source_id=ID, target='enemy', duration=C4_DURATION, origin=origin('c4'),
            buff=_buff('c4', name=C4_NAME, defense_shred=C4_DEFENSE_SHRED)))


# ---- 六命：薄冰舞踏 ---------------------------------------------------------------------

def collect_buffs(request, index):
    """六命持有薄冰舞踏时，神里绫华的重击伤害提高。只读查询。"""
    state = request.character_states.get(ID)
    own, member = owner(request)
    if state is None or member is None or index != own or not state.c6_ready:
        return []
    return [_buff('c6', name=C6_NAME, damage_bonus=C6_CHARGED_BONUS, damage_types=['charged'])]


def apply_c6(request, resolution, context, effects):
    """重击命中后，薄冰舞踏在零点五秒后清除（期间后续命中仍享受）。"""
    state = request.character_states.get(ID)
    skill = resolution.skill
    if (state is None or not state.c6_ready or state.c6_clearing or not context.hit
            or request.party[request.caster_index].character.id != ID or skill.damage_type != 'charged'):
        return
    state.c6_clearing = True
    record_rule('c6', True, '重击命中，薄冰舞踏将在零点五秒后清除', delay=C6_CLEAR_DELAY)
    state_event(effects, 'c6_clear', 'refresh', C6_CLEAR_DELAY)


def scale_c2(request, resolution, context, effects):
    """二命的小型霜见雪关扉造成原本百分之二十的伤害。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key not in ('burst_cut_c2', 'burst_bloom_c2'):
        return
    resolution.talent_multiplier *= C2_DAMAGE_RATIO / 100
    record_rule('c2', True, '小型霜见雪关扉造成原本百分之二十的伤害', ratio=C2_DAMAGE_RATIO)


def after_hit(request, resolution, context, effects, health_events):
    apply_a4(request, resolution, context, effects)
    apply_c6(request, resolution, context, effects)


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('infusion', 'frostflake', 'c6_clear', 'c6_ready')


def expire_ayaka(request, key):
    """推进指定状态并返回新请求：infusion（附魔结束）、frostflake（关扉结束）、
    c6_clear（清除薄冰舞踏，十秒后再获得）或 c6_ready（重新获得薄冰舞踏）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'infusion':
        state.infusion = False
    elif key == 'frostflake':
        state.frostflake_active = False
    elif key == 'c6_clear':
        state.c6_ready, state.c6_clearing = False, False
    elif key == 'c6_ready':
        state.c6_ready = True
    else:
        raise ValueError(f'Unknown Ayaka effect: {key}')
    record_rule('c6' if key.startswith('c6') else 'senho' if key == 'infusion' else 'frostflake',
                True, f'神里绫华状态 {key} 推进')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Ayaka actions require Ayaka as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [infuse(state, DEFINITION.damage(name, level, 'final')) for name in BASIC_ATTACKS[key]]
        if state.infusion:
            record_rule('infusion', True, '冰元素附魔', action=key)
    elif key == 'senho':
        effects.damages.append(DEFINITION.damage('senho', level_mode='final'))
        start_infusion(request, effects, state)
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        grant_a1(request, effects, member)
        effects.damages.append(DEFINITION.damage('skill', level, 'final'))
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        open_frostflake(request, effects, state, level, request.action.level)
    elif key in ('frostflake_cut', 'frostflake_bloom'):
        if not state.frostflake_active and key == 'frostflake_cut':
            raise ValueError('Frostflake cuts require an active Frostflake Seki no To')
        frostflake_damages(request, effects, key, cons)
        if key == 'frostflake_bloom':
            state.frostflake_active = False
            state_event(effects, 'frostflake', 'clear')
    else:
        raise ValueError(f'Unsupported Ayaka action: {key}')
    return effects
