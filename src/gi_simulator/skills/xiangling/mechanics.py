"""香菱：动作效果、锅巴、旋火轮与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/xiangling.json、constellations/xiangling.json；
喷火次数、旋火轮间隔与二命内爆时序参考 gcsim。单目标模拟，不模拟锅巴被扩散的火元素窗口。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffOrigin
from .actions import cast_guoba_tick, cast_pyronado_tick
from .definition import (CHARACTER_ID, DEFINITION, SKILL_NAME, BURST_NAME, A4_NAME, C1_NAME, C6_NAME, GUOBA_NAME,
                         A4_ATTACK_BONUS, A4_DURATION, C1_SHRED, C1_DURATION, C2_DELAY, C6_PYRO_BONUS,
                         GUOBA_LIFETIME_FRAMES, burst_duration)
from .models import XianglingState

ID = CHARACTER_ID
SOURCE = 'character:xiangling'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',) * 2,
    'normal_attack_4': ('normal_attack_4',) * 4,
    'normal_attack_5': ('normal_attack_5',),
    'charged_attack': ('charged_attack',),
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
    effects.state_events.append(StateEvent(source_id=ID, key=f'xiangling.{key}', operation=operation,
                                           duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, XianglingState())
    if not isinstance(state, XianglingState):
        raise ValueError('Invalid Xiangling state')


# ---- 锅巴出击 ---------------------------------------------------------------------------

def summon_guoba(request, effects, state, level):
    state.guoba_active, state.guoba_level = True, level
    record_rule('guoba', True, '唤出锅巴', level=level)
    effects.periodic_effects.append(PeriodicEffect(
        effect_id='xiangling.guoba', source_id=ID, name=GUOBA_NAME, target='enemy',
        duration=GUOBA_LIFETIME_FRAMES / 60,
        action=cast_guoba_tick(level=request.action.level, level_mode=request.action.level_mode),
        # 喷火首跳、间隔与次数见 battle_timings.json periods 与 battle.configure_period。
        interval=None, snapshot=True))


def guoba_tick(request, effects, state, cons):
    effects.damages.append(DEFINITION.damage('guoba', state.guoba_level, 'final'))
    if cons >= 1:
        record_rule('c1', True, '锅巴喷火命中，敌人火元素抗性降低', shred=C1_SHRED)
        effects.applied_effects.append(AppliedEffect(
            effect_id='xiangling.c1', source_id=ID, target='enemy', duration=C1_DURATION, origin=origin('c1'),
            buff=_buff('c1', name=C1_NAME, elemental_resistance_shred={Element.PYRO: C1_SHRED})))


def pick_up_chili(request, index=None):
    """突破四：锅巴消失后由 ``index``（默认当前场上角色）拾取辣椒；返回要施加的效果。"""
    effects = ActionEffects()
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return effects
    state.guoba_active = False
    if member.character.ascension < 4 or not state.chili_pickup:
        record_rule('a4', False, '未解锁突破四天赋或不拾取辣椒')
        return effects
    target = request.active_index if index is None else index
    record_rule('a4', True, '拾取辣椒，攻击力提高', target=request.party[target].character.id)
    effects.applied_effects.append(AppliedEffect(
        effect_id='xiangling.a4', source_id=ID, target='member', target_index=target, duration=A4_DURATION,
        origin=origin('a4'), buff=_buff('a4', name=A4_NAME, attack_percent=A4_ATTACK_BONUS)))
    return effects


# ---- 旋火轮 -----------------------------------------------------------------------------

def open_pyronado(request, effects, state, level, cons):
    duration = burst_duration(level, cons)
    state.pyronado_active, state.pyronado_level = True, level
    record_rule('pyronado', True, '甩出旋火轮', duration=duration, level=level)
    effects.periodic_effects.append(PeriodicEffect(
        effect_id='xiangling.pyronado', source_id=ID, name=BURST_NAME, target='enemy', duration=duration,
        action=cast_pyronado_tick(level=request.action.level, level_mode=request.action.level_mode),
        interval=None, snapshot=True))
    state.c6_pending = cons >= 6


def start_c6(request, effects, state, cons):
    """六命：旋火轮开始（第一次伤害）时，全队在旋火轮持续期间火元素伤害加成提高（在该次伤害之后生效）。"""
    if not state.c6_pending:
        return
    state.c6_pending = False
    duration = burst_duration(state.pyronado_level, cons)
    record_rule('c6', True, '旋火轮持续期间全队火元素伤害加成提高', bonus=C6_PYRO_BONUS)
    for index in range(len(request.party)):
        effects.applied_effects.append(AppliedEffect(
            effect_id='xiangling.c6', source_id=ID, target='member', target_index=index, duration=duration,
            origin=origin('c6'), buff=_buff('c6', name=C6_NAME, elemental_damage_bonus={Element.PYRO: C6_PYRO_BONUS})))


# ---- 二命：内爆 --------------------------------------------------------------------------

def apply_c2(request, resolution, context, effects):
    """普通攻击最后一击命中时，敌人没有内爆效果则施加，两秒后爆炸。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    skill = resolution.skill
    if (state is None or member is None or cons_of(member) < 2 or not context.hit
            or request.party[request.caster_index].character.id != ID or skill.source is None
            or skill.source.character_id != ID or skill.source.key != 'normal_attack_5'):
        return
    if state.implosion:
        record_rule('c2', False, '敌人已有内爆效果')
        return
    state.implosion = True
    record_rule('c2', True, '普攻最后一击施加内爆', delay=C2_DELAY)
    state_event(effects, 'implosion', 'refresh', C2_DELAY)
    effects.followups.append(FollowupAction(
        source_id=ID, reason='香菱二命内爆', phase='after_hit',
        skill=DEFINITION.damage('c2_implosion', level_mode='final')))


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('implosion',)


def expire_xiangling(request, key):
    """结束指定状态并返回新请求：guoba（锅巴消失，不拾取辣椒）、pyronado（旋火轮结束）或 implosion（内爆已爆炸）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'guoba':
        state.guoba_active = False
    elif key == 'pyronado':
        state.pyronado_active = False
    elif key == 'implosion':
        state.implosion = False
    else:
        raise ValueError(f'Unknown Xiangling effect: {key}')
    record_rule({'guoba': 'guoba', 'pyronado': 'pyronado', 'implosion': 'c2'}[key], True, f'香菱状态 {key} 结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Xiangling actions require Xiangling as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'skill':
        summon_guoba(request, effects, state, DEFINITION.action_level(request, 'combat2'))
    elif key == 'guoba_tick':
        if not state.guoba_active:
            raise ValueError('Guoba tick requires an active Guoba')
        guoba_tick(request, effects, state, cons)
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage(f'burst_swing_{i}', level, 'final') for i in (1, 2, 3)]
        open_pyronado(request, effects, state, level, cons)
    elif key == 'pyronado_tick':
        if not state.pyronado_active:
            raise ValueError('Pyronado tick requires an active Pyronado')
        effects.damages.append(DEFINITION.damage('pyronado', state.pyronado_level, 'final'))
        start_c6(request, effects, state, cons)
    else:
        raise ValueError(f'Unsupported Xiangling action: {key}')
    return effects
