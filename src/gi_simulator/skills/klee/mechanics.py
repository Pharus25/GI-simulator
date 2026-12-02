"""可莉：砰砰、蹦蹦炸弹、轰轰火花、突破天赋与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/klee.json、constellations/klee.json；普攻延迟与提前取消、重击前摇与
锁面板时机、蹦蹦炸弹参数与锁面板、轰轰火花 6 波次与随机段数、一命递增概率与六命回能时机参考 gcsim。体力消耗与
突破三探索天赋不模拟。二命减防按本地数据 23%（gcsim 为 23.3%）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .definition import (CHARACTER_ID, DEFINITION, SKILL_NAME, BURST_NAME, A1_NAME, A4_NAME, C1_NAME, C2_NAME, C4_NAME,
                         C6_NAME, SPARK_NAME, A1_CHARGED_BONUS, A4_ENERGY, A4_ICD, C2_DEFENSE_SHRED, C2_DURATION,
                         C6_PYRO_BONUS, C6_DURATION, NORMAL_TRAVEL_DEFAULT, SKILL_BOUNCE_HITMARKS, SKILL_DEFAULT_BOUNCE,
                         SKILL_MAX_BOUNCE, SKILL_DEFAULT_MINE, SKILL_MAX_MINE, SKILL_DEFAULT_MINE_DELAY,
                         BURST_TOTAL_FRAMES, TRAVEL_PARAMS, PLUNGE_PARAMS, SKILL_PARAMS)
from .models import KleeState

ID = CHARACTER_ID
SOURCE = 'character:klee'
NORMALS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3')
EXPIRY_KEYS = ('spark', 'burst', 'a4_icd')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'klee.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, KleeState())


def own_key(request, skill):
    """可莉自己造成的伤害段的分量名；其他来源返回 None。"""
    if request.party[request.caster_index].character.id != ID or skill.source is None or skill.source.character_id != ID:
        return None
    return skill.source.key


def parse_travel(params):
    unknown = set(params) - TRAVEL_PARAMS
    if unknown:
        raise ValueError(f'Klee attack does not accept parameters: {", ".join(sorted(unknown))}')
    travel = params.get('travel', NORMAL_TRAVEL_DEFAULT)
    if type(travel) is not int or travel < 0:
        raise ValueError('Klee travel must be a nonnegative integer')
    return travel


def parse_collision(params):
    unknown = set(params) - PLUNGE_PARAMS
    if unknown:
        raise ValueError(f'Klee plunge does not accept parameters: {", ".join(sorted(unknown))}')
    collision = params.get('collision', 0)
    if collision not in (0, 1):
        raise ValueError('Klee plunge collision must be 0 or 1')
    return collision


def parse_skill_params(params):
    """蹦蹦炸弹参数：``(bounce, mine, mine_delay, release)``，默认同 gcsim (1, 2, 240, 1)。"""
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Klee skill does not accept parameters: {", ".join(sorted(unknown))}')
    bounce = params.get('bounce', SKILL_DEFAULT_BOUNCE)
    mine = params.get('mine', SKILL_DEFAULT_MINE)
    mine_delay = params.get('mine_delay', SKILL_DEFAULT_MINE_DELAY)
    release = params.get('release', 1)
    if type(bounce) is not int or not 0 <= bounce <= SKILL_MAX_BOUNCE:
        raise ValueError(f'Klee skill bounce must be in 0..{SKILL_MAX_BOUNCE}')
    if type(mine) is not int or not 0 <= mine <= SKILL_MAX_MINE:
        raise ValueError(f'Klee skill mine must be in 0..{SKILL_MAX_MINE}')
    if type(mine_delay) is not int or mine_delay < 0:
        raise ValueError('Klee skill mine_delay must be a nonnegative integer')
    if release not in (0, 1):
        raise ValueError('Klee skill release must be 0 or 1')
    return bounce, mine, mine_delay, release


def skill_hit_schedule(bounce, mine, mine_delay):
    """按命中时刻排序的蹦蹦炸弹命中列表：``(frame, component_key, aura_units, blunt)``。"""
    entries = [(SKILL_BOUNCE_HITMARKS[i], 'skill_bounce', 2.0 if i == 2 else 1.0, True) for i in range(bounce)]
    entries.extend((mine_delay, 'skill_mine', 1.0, False) for _ in range(mine))
    entries.sort(key=lambda item: item[0])
    return entries


# ---- 命中前后规则 ----------------------------------------------------------------------------

def before_own_hit(request, resolution, context, effects):
    """突破一（显式接口）：消耗爆裂火花使本次重击伤害提升 50%（按帧战斗已在重击锁面板时刻消费）。"""
    if request.stat_snapshot is not None:
        return
    if own_key(request, resolution.skill) != 'charged_attack':
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or member.character.ascension < 1 or not state.spark:
        return
    state.spark = False
    state_event(effects, 'spark', 'clear')
    resolution.buffs.append(buff('a1', name=SPARK_NAME, damage_bonus=A1_CHARGED_BONUS))
    record_rule('a1', True, f'{A1_NAME}：消耗{SPARK_NAME}，本次重击伤害提升', bonus=A1_CHARGED_BONUS)


def after_own_hit(request, resolution, context, effects):
    """突破四：重击暴击全队恢复 2 点能量；二命：诡雷命中使敌人防御力降低 23%（10 秒）。"""
    if not context.hit:
        return
    key = own_key(request, resolution.skill)
    if key is None:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    if key == 'charged_attack' and member.character.ascension >= 4 and context.critical:
        if state.a4_ready:
            state.a4_ready = False
            state_event(effects, 'a4_icd', 'activate', A4_ICD)
            for m in request.party:
                effects.energy_events.append(EnergyEvent(
                    kind='direct_energy', source_id=ID, target_id=m.character.id, amount=A4_ENERGY, reason=A4_NAME))
            record_rule('a4', True, f'{A4_NAME}：重击暴击，全队恢复元素能量', energy=A4_ENERGY)
        else:
            record_rule('a4', False, f'{A4_NAME}：冷却中')
    if key == 'skill_mine' and cons_of(member) >= 2:
        effects.applied_effects.append(AppliedEffect(
            source_id=ID, effect_id='klee.c2', target='enemy', duration=C2_DURATION,
            origin=origin('c2'), buff=buff('c2', name=C2_NAME, defense_shred=C2_DEFENSE_SHRED)))
        record_rule('c2', True, f'{C2_NAME}：诡雷命中，敌人防御力降低',
                    defense_shred=C2_DEFENSE_SHRED, duration=C2_DURATION)


# ---- 状态与到期 ------------------------------------------------------------------------------

def expire_klee(request, key):
    """清除指定状态并返回新请求：``spark``、``burst``、``a4_icd``。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Klee effect: {key}')
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'spark':
        state.spark = False
    elif key == 'burst':
        state.burst_active = False
    else:
        state.a4_ready = True
    record_rule('expire', True, f'可莉状态到期：{key}')


# ---- 动作入口 --------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    params = request.action.params
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    cons = cons_of(member)
    effects = ActionEffects()
    if key in NORMALS:
        parse_travel(params)
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(key, level, 'final')]
    elif key == 'charged_attack':
        parse_travel(params)
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage('charged_attack', level, 'final')]
    elif key == 'plunge_collision':
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage('plunge_collision', level, 'final')]
    elif key in ('low_plunge', 'high_plunge'):
        collision = parse_collision(params)
        level = DEFINITION.action_level(request, 'combat1')
        damages = [DEFINITION.damage('plunge_collision', level, 'final')] if collision else []
        damages.append(DEFINITION.damage(key, level, 'final'))
        effects.damages = damages
    elif key == 'skill':
        bounce, mine, mine_delay, release = parse_skill_params(params)
        if release == 0:
            record_rule('skill', True, f'{SKILL_NAME}：提前取消，仅触发施放事件')
        else:
            level = DEFINITION.action_level(request, 'combat2')
            schedule = skill_hit_schedule(bounce, mine, mine_delay)
            effects.damages = [DEFINITION.damage(comp, level, 'final') for _, comp, _, _ in schedule]
            record_rule('skill', True, f'施放{SKILL_NAME}', bounce=bounce, mine=mine, mine_delay=mine_delay)
    elif key == 'skill_hold':
        raise ValueError('Klee Jumpy Dumpty has no hold form; use skill')
    elif key == 'burst':
        state.burst_active = True
        state_event(effects, 'burst', 'refresh', BURST_TOTAL_FRAMES / 60)
        if cons >= 6:
            c6_buff = buff('c6', name=C6_NAME, elemental_damage_bonus={Element.PYRO: C6_PYRO_BONUS})
            for i in range(len(request.party)):
                effects.applied_effects.append(AppliedEffect(
                    source_id=ID, effect_id='klee.c6', target='member', target_index=i,
                    duration=C6_DURATION, origin=origin('c6'), buff=c6_buff.model_copy(deep=True)))
            record_rule('c6', True, f'{C6_NAME}：全队火元素伤害加成', bonus=C6_PYRO_BONUS, duration=C6_DURATION)
        record_rule('burst', True, f'开启{BURST_NAME}', duration=BURST_TOTAL_FRAMES / 60)
    elif key == 'burst_wave':
        hits = params.get('hits', 3)
        if type(hits) is not int or not 3 <= hits <= 5:
            raise ValueError('Klee burst_wave hits must be in 3..5')
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst_spark', level, 'final') for _ in range(hits)]
        record_rule('burst', True, f'{BURST_NAME}波次攻击', hits=hits)
    elif key == 'c1_spark':
        if cons < 1:
            raise ValueError('Klee c1_spark requires Constellation 1')
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('c1_spark', level, 'final')]
        record_rule('c1', True, f'{C1_NAME}：额外火花攻击')
    elif key == 'c4_explosion':
        if cons < 4:
            raise ValueError('Klee c4_explosion requires Constellation 4')
        state.burst_active = False
        state_event(effects, 'burst', 'clear')
        effects.damages = [DEFINITION.damage('c4_explosion', 1, 'final')]
        record_rule('c4', True, f'{C4_NAME}：轰轰火花期间退场爆炸')
    else:
        raise ValueError(f'Unsupported Klee action: {key}')
    return effects
