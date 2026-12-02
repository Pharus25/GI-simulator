"""琴：风压剑、蒲公英之风与领域、顺风而行、听凭风引与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/jean.json、constellations/jean.json；领域时序、出入领域伤害次数、
产球与四命的判定方式参考 gcsim。突破一的 50% 几率在显式接口由调用方用 ``JeanHitInputs`` 确认，按帧战斗抽样。
领域令角色持续受到风元素影响：按帧战斗在每次持续治疗判定时扩散当前场上角色身上的元素（gcsim 的自身扩散）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin
from .definition import (CHARACTER_ID, DEFINITION, ENERGY_MAX, BURST_NAME, FIELD_NAME, A1_NAME, A4_NAME, C1_NAME,
                         C4_NAME, C6_NAME, A1_HEAL_RATIO, A4_ENERGY_RATIO, C1_DAMAGE_BONUS, C1_HOLD_FRAMES, C4_SHRED,
                         C6_REDUCTION, C6_HITS, C6_DURATION, FIELD_START, FIELD_FRAMES, FIELD_TICKS,
                         C4_LINGER_FRAMES, SKILL_MAX_HOLD_FRAMES, SKILL_PARAMS, BURST_PARAMS)
from .models import JeanHitInputs, JeanState

ID = CHARACTER_ID
SOURCE = 'character:jean'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4', 'normal_attack_5',
                 'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge')
NORMAL_ATTACKS = BASIC_ATTACKS[:5]


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'jean.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, JeanState())


# ---- 动作参数 -----------------------------------------------------------------------------

def hold_frames(params):
    """风压剑长按帧数（gcsim ``skill[hold=N]``，至多 300 帧）；0 为点按。"""
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Jean skill does not accept parameters: {", ".join(sorted(unknown))}')
    hold = params.get('hold', 0)
    if hold < 0:
        raise ValueError('Jean skill hold must be at least 0 frames')
    return min(hold, SKILL_MAX_HOLD_FRAMES)


def enter_frames(params):
    """敌人进入领域的各次出入领域伤害相对施放的帧（gcsim ``burst[enter=N,enter_delay=M]``）：第一次在领域展开时，
    其后每隔 ``enter_delay``（默认 600 / N）帧一次。"""
    unknown = set(params) - BURST_PARAMS
    if unknown:
        raise ValueError(f'Jean burst does not accept parameters: {", ".join(sorted(unknown))}')
    enter = max(params.get('enter', 1), 1)
    delay = params.get('enter_delay', FIELD_FRAMES // enter)
    if delay < 0:
        raise ValueError('Jean burst enter_delay must be at least 0 frames')
    return [FIELD_START + i * delay for i in range(enter)]


# ---- 天赋与命座 ---------------------------------------------------------------------------

def before_own_hit(request, resolution, context, effects):
    """一命：长按至少 1 秒的风压剑伤害提升 40%。"""
    skill = resolution.skill
    state = request.character_states.get(ID)
    if (state is None or not state.skill_c1 or skill.source is None or skill.source.character_id != ID
            or skill.source.key != 'skill'):
        return
    resolution.buffs.append(buff('c1', name=C1_NAME, damage_bonus=C1_DAMAGE_BONUS))
    record_rule('c1', True, '风压剑长按超过 1 秒，伤害提升', bonus=C1_DAMAGE_BONUS)


def a1_healing():
    return HealingEffect(target='party', healing=Healing(
        name=A1_NAME, scaling_stat=ScalingStat.ATTACK, multiplier=A1_HEAL_RATIO))


def after_own_hit(request, resolution, context, effects, health_events):
    """突破一：普通攻击命中时 50% 几率为全队恢复生命值（是否触发由 ``JeanHitInputs.a1_heal`` 给出）。"""
    skill = resolution.skill
    if (request.party[request.caster_index].character.id != ID or skill.source is None
            or skill.source.character_id != ID or skill.source.key not in NORMAL_ATTACKS or not context.hit):
        return
    _, member = owner(request)
    if member.character.ascension < 1:
        return
    inputs = context.character_inputs.get(ID)
    if not isinstance(inputs, JeanHitInputs) or not inputs.a1_heal:
        record_rule('a1', False, '普通攻击命中，未触发治疗')
        return
    effects.healings.append(a1_healing())
    record_rule('a1', True, '普通攻击命中，为全队恢复生命值', ratio=A1_HEAL_RATIO)


def reduce_incoming(request, effects):
    """六命：领域存在时，或领域消失后 10 秒内的前 3 次受击，当前场上角色受到的伤害降低 35%。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if (state is None or member is None or cons_of(member) < 6 or not request.incoming_damage
            or request.caster_index != request.active_index):
        return
    if state.field_active:
        effects.incoming_damage_multiplier *= 1 - C6_REDUCTION / 100
        record_rule('c6', True, '蒲公英领域内受到的伤害降低', reduction=C6_REDUCTION)
    elif state.c6_hits > 0:
        state.c6_hits -= 1
        effects.incoming_damage_multiplier *= 1 - C6_REDUCTION / 100
        record_rule('c6', True, '离开领域后受到的伤害降低', reduction=C6_REDUCTION, remaining=state.c6_hits)


# ---- 蒲公英领域 ---------------------------------------------------------------------------

def field_healing(level, party):
    if party:
        percent, flat, target, name = 'burst_heal_percent', 'burst_heal_flat', 'party', f'{BURST_NAME}·领域发动治疗'
    else:
        percent, flat, target, name = 'field_heal_percent', 'field_heal_flat', 'active', f'{FIELD_NAME}·持续治疗'
    return HealingEffect(target=target, healing=Healing(
        name=name, scaling_stat=ScalingStat.ATTACK, multiplier=DEFINITION.named_parameter(percent, level) * 100,
        flat=DEFINITION.named_parameter(flat, level)))


def field_tick(request, effects, state):
    """一次领域判定：第 0 次为展开时的全队治疗，之后为当前场上角色的持续治疗；最后一次同时结算离开领域的伤害。"""
    if not state.field_active or state.field_ticks > FIELD_TICKS:
        raise ValueError('Jean field tick requires an active Dandelion Field')
    index = state.field_ticks
    state.field_ticks += 1
    effects.healings.append(field_healing(state.field_level, party=index == 0))
    if index == FIELD_TICKS:
        effects.damages = [DEFINITION.damage('field_enter_exit', state.field_level, 'final')]
        record_rule('field', True, '领域消失，敌人离开领域')


def expire_jean(request, key):
    """清除指定状态并返回新请求：field（蒲公英领域消失）、c6（领域外的六命减伤到期）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


EXPIRY_KEYS = ('field', 'c6')


def expire_in_place(request, key):
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Jean effect: {key}')
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'field':
        state.field_active = False
        _, member = owner(request)
        state.c6_hits = C6_HITS if member is not None and cons_of(member) >= 6 else 0
        record_rule('expire', True, '蒲公英领域消失')
    else:
        state.c6_hits = 0
        record_rule('expire', True, '六命领域外减伤到期')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    cons = cons_of(member)
    effects = ActionEffects()
    params = request.action.params
    if key in BASIC_ATTACKS:
        effects.damages = [DEFINITION.damage(key, DEFINITION.action_level(request, 'combat1'), 'final')]
    elif key == 'skill':
        hold = hold_frames(params)
        state.skill_c1 = cons >= 1 and hold >= C1_HOLD_FRAMES
        effects.damages = [DEFINITION.damage('skill', DEFINITION.action_level(request, 'combat2'), 'final')]
    elif key == 'skill_hold':
        raise ValueError('Jean: use skill[hold=N] (frames) for a held Gale Blade')
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        enters = enter_frames(params)
        effects.damages = [DEFINITION.damage('field_enter_exit', level, 'final'), DEFINITION.damage('burst', level, 'final'),
                           *(DEFINITION.damage('field_enter_exit', level, 'final') for _ in enters[1:])]
        state.field_active, state.field_level, state.field_ticks, state.c6_hits = True, level, 0, 0
        duration = (FIELD_FRAMES + 1) / 60
        record_rule('burst', True, f'展开{FIELD_NAME}', enters=len(enters))
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='jean.field', source_id=ID, name=FIELD_NAME, target='party', duration=duration,
            action=DEFINITION.action('field_tick', request.action.level, request.action.level_mode),
            # 判定的首跳、间隔与次数见 battle_timings.json periods；治疗与离开领域的伤害锁定面板（gcsim 同）。
            interval=None, snapshot=True))
        if cons >= 4:
            # 领域展开时即生效，覆盖同帧的进入领域伤害（gcsim 在展开前一帧施加）。
            shred = AppliedEffect(
                effect_id='jean.c4', source_id=ID, target='enemy', duration=(FIELD_FRAMES + C4_LINGER_FRAMES) / 60,
                buff=buff('c4', name=C4_NAME, elemental_resistance_shred={Element.ANEMO: C4_SHRED}), origin=origin('c4'))
            effects.immediate_effects.append(shred)
            effects.applied_effects.append(shred)
            record_rule('c4', True, '领域内敌人风元素抗性降低', shred=C4_SHRED)
        if member.character.ascension >= 4:
            effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                                     amount=ENERGY_MAX * A4_ENERGY_RATIO, reason=A4_NAME))
            record_rule('a4', True, '施放蒲公英之风后恢复元素能量', energy=ENERGY_MAX * A4_ENERGY_RATIO)
    elif key == 'field_tick':
        field_tick(request, effects, state)
    else:
        raise ValueError(f'Unsupported Jean action: {key}')
    return effects
